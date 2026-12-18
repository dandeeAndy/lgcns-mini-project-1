"""학습 튜터가 읽는 저장소 묶음."""

from dataclasses import dataclass

from til_ai.db.til_posts import TilPosts
from til_ai.retrieval.vector_store import ChunkTable


@dataclass(frozen=True)
class TutorResources:
    """튜터의 Tool이 읽는 저장소. 서버가 기동할 때 한 번 만들고 모든 요청이 함께 쓴다."""

    chunk_table: ChunkTable
    til_posts: TilPosts
