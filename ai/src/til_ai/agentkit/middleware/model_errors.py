"""모델 호출의 OpenAI 실패를 ServiceError로 바꾸는 미들웨어."""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse

from til_ai.agentkit.chat_model import model_call_errors, warn_if_cut


class ModelErrorMiddleware(AgentMiddleware[Any, Any, Any]):
    """모델 호출마다 OpenAI 실패와 조각 사이 시간 초과를 ServiceError로 바꾼다.

    답이 최대 토큰 수에서 잘렸으면 경고 로그를 남긴다.
    """

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        with model_call_errors():
            response = await handler(request)
        for message in response.result:
            warn_if_cut(message)
        return response
