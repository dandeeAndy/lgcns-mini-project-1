import pytest

from til_ai.agents.tutor.tools.formatting import one_line


@pytest.mark.parametrize(
    "raw",
    ["가\n나", "가\r\n나", "가\r나", "가 나", "가\x0b나", "가\t \t나", "  가   나  "],
    ids=["lf", "crlf", "cr", "line-separator", "vertical-tab", "tabs", "spaces"],
)
def test_one_line_folds_every_line_break_and_space_run(raw):
    assert one_line(raw) == "가 나"
