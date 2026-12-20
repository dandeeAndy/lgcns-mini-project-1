"""모델을 부를 때마다 튜터의 시스템 프롬프트를 요청 맨 앞에 두는 미들웨어."""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents import AgentState
from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.prompt import system_prompt


class TutorPromptMiddleware(AgentMiddleware[AgentState[Any], TutorContext, Any]):
    """모델을 부를 때마다 실행 문맥의 오늘로 시스템 프롬프트를 만들어 요청 맨 앞에 둔다.

    프롬프트는 상태의 `messages`에 쌓이지 않고, 모델 호출 한 번의 요청에만 들어간다.
    """

    async def awrap_model_call(
        self,
        request: ModelRequest[TutorContext],
        handler: Callable[[ModelRequest[TutorContext]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        prompt = system_prompt(request.runtime.context.today)
        return await handler(request.override(system_message=prompt))
