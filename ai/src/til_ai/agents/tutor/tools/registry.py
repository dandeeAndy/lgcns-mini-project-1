"""학습 튜터가 모델에게 주는 Tool 목록. Tool을 더하면 그 모듈의 `SPEC`을 여기에 더한다."""

from til_ai.agents.tutor.tools import category_count, recent_tils, search
from til_ai.agents.tutor.tools.spec import BuiltTool, ToolContext, ToolSpec

TOOL_SPECS: tuple[ToolSpec, ...] = (search.SPEC, recent_tils.SPEC, category_count.SPEC)
"""모델에게 주는 Tool. 이 순서대로 모델에게 보인다."""


def build_tools(context: ToolContext) -> list[BuiltTool]:
    """`context.member_id` 회원의 기록만 읽는 Tool을 만든다.

    회원 번호는 Tool에 묶여 있어 모델이 고를 수 없다. 만든 Tool의 이름이 정의와 다르면
    반복문이 진행 표시와 출처를 찾지 못하므로 여기서 멈춘다.
    """
    built = [BuiltTool(spec=spec, tool=spec.make(context)) for spec in TOOL_SPECS]
    for item in built:
        if item.tool.name != item.spec.name:
            raise RuntimeError(f"Tool 이름 {item.tool.name}이 정의 {item.spec.name}와 다릅니다.")
    return built
