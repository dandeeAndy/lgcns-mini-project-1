import asyncio
from datetime import date

from fakes import SpyChatModel
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, SystemMessage

from til_ai.agents.tutor.context import TutorContext
from til_ai.agents.tutor.middleware.system_prompt import TutorPromptMiddleware
from til_ai.agents.tutor.prompt import system_prompt


def ask(model: SpyChatModel, today: date) -> dict[str, object]:
    graph = create_agent(
        model, [], middleware=[TutorPromptMiddleware()], context_schema=TutorContext
    )
    context = TutorContext(member_id=7, today=today)
    return asyncio.run(graph.ainvoke({"messages": [HumanMessage("질문")]}, context=context))


def test_prompt_with_context_day_goes_first_in_every_model_call():
    model = SpyChatModel(replies=[["답"]])

    ask(model, date(2026, 12, 17))
    ask(model, date(2026, 12, 18))

    assert [sent[0] for sent in model.received] == [
        system_prompt(date(2026, 12, 17)),
        system_prompt(date(2026, 12, 18)),
    ]
    assert [sent[1:] for sent in model.received] == [[HumanMessage("질문")]] * 2


def test_prompt_is_not_kept_in_state_messages():
    final = ask(SpyChatModel(replies=[["답"]]), date(2026, 12, 17))

    assert not any(isinstance(message, SystemMessage) for message in final["messages"])
