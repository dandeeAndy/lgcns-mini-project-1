from langchain_core.messages import HumanMessage, SystemMessage

from til_ai.agents.tutor.agent import PROMPT_PATH, TUTOR_PROMPT, build_messages


def test_prompt_has_only_context_and_question_slots():
    assert set(TUTOR_PROMPT.input_variables) == {"context", "question"}


def test_build_messages_puts_prompt_first_and_question_second():
    messages = build_messages("N+1 문제가 뭐야?")

    assert [type(message) for message in messages] == [SystemMessage, HumanMessage]
    assert messages[0].content == PROMPT_PATH.read_text(encoding="utf-8").format(context="")
    assert messages[1].content == "N+1 문제가 뭐야?"


def test_build_messages_keeps_braces_in_question():
    messages = build_messages("dict는 {key: value}로 쓰지?")

    assert messages[1].content == "dict는 {key: value}로 쓰지?"
