"""학습 튜터가 모델에게 주는 Tool 목록. Tool을 더하면 그 모듈의 `make_..._tool`을 여기에 더한다."""

from langchain_core.tools import BaseTool

from til_ai.agents.tutor.resources import TutorResources
from til_ai.agents.tutor.tools.category_count import make_category_count_tool
from til_ai.agents.tutor.tools.recent_tils import make_recent_tils_tool
from til_ai.agents.tutor.tools.search import make_search_tool
from til_ai.config import Settings


def build_tools(resources: TutorResources, settings: Settings) -> list[BaseTool]:
    """튜터의 Tool을 모델에게 보일 순서대로 만든다.

    Tool에는 저장소와 설정만 들어가고, 질문한 회원과 오늘은 Tool이 실행할 때 실행 문맥에서
    읽는다. 그래서 서버가 기동할 때 한 번 만든 Tool을 모든 질문이 함께 쓴다.
    """
    return [
        make_search_tool(resources.chunk_table, settings),
        make_recent_tils_tool(resources.til_posts, settings.tutor),
        make_category_count_tool(resources.til_posts),
    ]
