import pytest
from fakes import SpyChatModel
from langchain_core.exceptions import ModelAPIError, ModelRateLimitError

from til_ai.agentkit.middleware.model_errors import ModelErrorMiddleware
from til_ai.errors import ErrorCode, ServiceError


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (ModelRateLimitError("fake"), ErrorCode.AI_RATE_LIMITED),
        (ModelAPIError("fake"), ErrorCode.AI_UNAVAILABLE),
        (TimeoutError("fake"), ErrorCode.AI_UNAVAILABLE),
    ],
    ids=["rate-limit", "server-error", "chunk-timeout"],
)
def test_model_errors_turn_failed_model_call_into_service_error(run_agent, error, code):
    model = SpyChatModel(replies=[["반쯤"]], error=error)

    with pytest.raises(ServiceError) as caught:
        run_agent(model, [], [ModelErrorMiddleware()])

    assert caught.value.code is code


def test_model_errors_pass_answer_through(run_agent):
    model = SpyChatModel(replies=[["답"]])

    run = run_agent(model, [], [ModelErrorMiddleware()])

    assert run.messages[-1].text == "답"
