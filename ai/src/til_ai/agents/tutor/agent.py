import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from pathlib import Path

from langchain_core.callbacks.manager import atrace_as_chain_group
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool

from til_ai.agentkit.chat_model import stream_model_call
from til_ai.agentkit.tool_calls import check_tool_call, reject_tool_call
from til_ai.agents.tutor.schemas import (
    ChatRequest,
    ChatTurn,
    Delta,
    Done,
    Progress,
    Source,
    TutorEvent,
)
from til_ai.agents.tutor.tools import SEARCH_TOOL, build_tools, found_chunks
from til_ai.config import Settings, TutorSettings
from til_ai.errors import UNAVAILABLE_MESSAGE, ErrorCode, ServiceError
from til_ai.retrieval.search import FoundChunk
from til_ai.retrieval.vector_store import ChunkTable

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).with_name("prompt.md")

TUTOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", PROMPT_PATH.read_text(encoding="utf-8")),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]
)

GENERATING = Progress(step="generating", message="답을 만드는 중…")
SEARCHING = Progress(step="searching", message="내 TIL에서 찾는 중…")

PROGRESS_BY_TOOL = {SEARCH_TOOL: SEARCHING}
"""Tool을 실행하기 직전에 보내는 진행 표시. 여기 없는 Tool은 진행 표시 없이 실행한다."""


def build_messages(question: str, history: Sequence[ChatTurn]) -> list[BaseMessage]:
    return TUTOR_PROMPT.format_messages(
        history=[_history_message(turn) for turn in history], question=question
    )


def _history_message(turn: ChatTurn) -> BaseMessage:
    if turn.role == "user":
        return HumanMessage(turn.content)
    return AIMessage(turn.content)


def recent_history(history: Sequence[ChatTurn], limits: TutorSettings) -> list[ChatTurn]:
    """모델이 한 번에 읽을 수 있게 앞 대화를 글자 수 예산 안으로 줄인다.

    오래된 것부터 버리고, 남은 앞 대화가 튜터 답으로 시작하지 않게 한다.
    """
    kept: list[ChatTurn] = []
    chars = 0
    for turn in reversed(history):
        chars += len(turn.content)
        if chars > limits.max_history_chars:
            break
        kept.append(turn)
    kept.reverse()
    while kept and kept[0].role == "assistant":
        kept.pop(0)
    if len(kept) < len(history):
        logger.warning("앞 대화 %s줄 가운데 한도 안의 최근 %s줄만 씁니다.", len(history), len(kept))
    return kept


def run(
    request: ChatRequest, *, model: BaseChatModel, table: ChunkTable, settings: Settings
) -> AsyncGenerator[TutorEvent, None]:
    """질문을 바로 검사하고, 통과하면 답 이벤트 스트림을 돌려준다.

    검사에 실패하면 스트림을 돌려주기 전에 ServiceError를 낸다.
    스트림 안의 실패는 스트림을 읽을 때 ServiceError로 나온다.
    """
    limit = settings.tutor.max_question_length
    if len(request.question) > limit:
        raise ServiceError(ErrorCode.QUESTION_TOO_LONG, f"질문은 {limit}자 이하로 입력해 주세요.")
    messages = build_messages(request.question, recent_history(request.history, settings.tutor))
    tools = build_tools(table, member_id=request.member_id, settings=settings)
    return _answer(
        request.question,
        messages,
        model=model,
        tools=tools,
        max_model_calls=settings.tutor.max_model_calls,
    )


async def _answer(
    question: str,
    messages: list[BaseMessage],
    *,
    model: BaseChatModel,
    tools: Sequence[BaseTool],
    max_model_calls: int,
) -> AsyncGenerator[TutorEvent, None]:
    """모델이 Tool을 그만 요청할 때까지 모델 호출과 Tool 실행을 되풀이한다.

    글은 오는 대로 내보낸다. 마지막 호출은 Tool을 끄고 부르고 그 답의 Tool 요청은
    실행하지 않으므로, 모델 호출은 `max_model_calls`번을 넘지 않는다.
    질문 하나의 호출들은 한 기록으로 묶는다.
    """
    tools_by_name = {tool.name: tool for tool in tools}
    with_tools = model.bind_tools(tools)
    answer_only = model.bind_tools(tools, tool_choice="none")
    parts: list[str] = []
    found: list[FoundChunk] = []
    async with atrace_as_chain_group("tutor", inputs={"question": question}) as group:
        config = RunnableConfig(callbacks=group)
        for call_no in range(1, max_model_calls + 1):
            last_call = call_no == max_model_calls
            if last_call and call_no > 1:
                logger.warning("모델 호출 상한(%s번)에 닿아 Tool 없이 답하게 합니다.", call_no)
            yield GENERATING
            chunks: list[AIMessageChunk] = []
            llm = answer_only if last_call else with_tools
            async with aclosing(stream_model_call(llm, messages, config=config)) as stream:
                async for chunk in stream:
                    if chunk.text:
                        parts.append(chunk.text)
                        yield Delta(text=chunk.text)
                    chunks.append(chunk)
            reply = chunks[0] + chunks[1:]
            if last_call or not (reply.tool_calls or reply.invalid_tool_calls):
                break
            messages.append(reply)
            for call in reply.tool_calls:
                rejected = check_tool_call(call, tools_by_name)
                if rejected is not None:
                    messages.append(rejected)
                    continue
                if progress := PROGRESS_BY_TOOL.get(call["name"]):
                    yield progress
                result = await tools_by_name[call["name"]].ainvoke(call, config=config)
                messages.append(result)
                found.extend(found_chunks(result))
            messages.extend(reject_tool_call(call) for call in reply.invalid_tool_calls)
        answer = "".join(parts)
        if not answer.strip():
            logger.warning("OpenAI가 빈 답을 돌려줬습니다.")
            raise ServiceError(ErrorCode.AI_UNAVAILABLE, UNAVAILABLE_MESSAGE)
        done = Done(answer=answer, sources=_sources(found))
        await group.on_chain_end(done.model_dump(mode="json"))
    yield done


def _sources(found: Sequence[FoundChunk]) -> list[Source]:
    """찾은 순서대로, 같은 글은 한 번만 출처로 만든다."""
    sources: dict[int, Source] = {}
    for chunk in found:
        sources.setdefault(
            chunk.post_id,
            Source(post_id=chunk.post_id, title=chunk.title, study_date=chunk.study_date),
        )
    return list(sources.values())
