from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from til_ai.agents.tutor.agent import PROMPT_PATH, TUTOR_PROMPT, build_messages
from til_ai.agents.tutor.schemas import ChatTurn
from til_ai.agents.tutor.tools import CHUNK_TAG, NO_CHUNKS_FOUND, build_tools


def test_prompt_has_only_history_and_question_slots():
    assert set(TUTOR_PROMPT.input_variables) == {"history", "question"}


def test_build_messages_puts_prompt_first_and_question_second():
    messages = build_messages("N+1 문제가 뭐야?", [])

    assert [type(message) for message in messages] == [SystemMessage, HumanMessage]
    assert messages[0].content == PROMPT_PATH.read_text(encoding="utf-8")
    assert messages[1].content == "N+1 문제가 뭐야?"


def test_build_messages_keeps_braces_in_question():
    messages = build_messages("dict는 {key: value}로 쓰지?", [])

    assert messages[1].content == "dict는 {key: value}로 쓰지?"


def test_build_messages_puts_history_in_order_before_question():
    history = [
        ChatTurn(role="user", content="N+1이 뭐야?"),
        ChatTurn(role="assistant", content="연관 조회가 반복되는 문제입니다."),
    ]

    messages = build_messages("해결법은?", history)

    assert [type(message) for message in messages] == [
        SystemMessage,
        HumanMessage,
        AIMessage,
        HumanMessage,
    ]
    assert [message.content for message in messages[1:]] == [
        "N+1이 뭐야?",
        "연관 조회가 반복되는 문제입니다.",
        "해결법은?",
    ]


def test_build_messages_keeps_braces_in_history():
    history = [ChatTurn(role="assistant", content="{history}와 {question}은 그대로 둡니다.")]

    messages = build_messages("왜?", history)

    assert messages[1].content == "{history}와 {question}은 그대로 둡니다."


def test_prompt_explains_tools_and_their_answers(fake_table, settings):
    prompt = PROMPT_PATH.read_text(encoding="utf-8")

    for tool in build_tools(fake_table, member_id=7, settings=settings):
        assert tool.name in prompt
    assert NO_CHUNKS_FOUND in prompt
    assert f"<{CHUNK_TAG}>" in prompt


def test_prompt_uses_contract_wording_for_missing_record():
    assert "TIL에 관련 기록이 없어요" in PROMPT_PATH.read_text(encoding="utf-8")
