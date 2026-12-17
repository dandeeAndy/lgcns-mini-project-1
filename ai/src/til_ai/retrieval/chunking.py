from dataclasses import dataclass
from datetime import date

from langchain_core.documents import Document
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter, TextSplitter

from til_ai.config import Settings
from til_ai.retrieval.vector_store import ChunkMetadata


@dataclass(frozen=True)
class TilPost:
    """색인할 TIL 글 하나."""

    post_id: int
    member_id: int
    title: str
    category: str
    study_date: date
    content: str


def build_splitter(settings: Settings) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter.from_language(
        Language.MARKDOWN,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )


def split_post(post: TilPost, splitter: TextSplitter) -> list[Document]:
    """본문을 나누고, 어느 글의 조각인지 알 수 있게 조각마다 `[제목 / 날짜]`를 앞에 붙인다."""
    study_date = post.study_date.isoformat()
    head = f"[{post.title} / {study_date}]"
    metadata = ChunkMetadata(
        member_id=post.member_id,
        post_id=post.post_id,
        title=post.title,
        study_date=study_date,
        category=post.category,
    )
    return [
        Document(page_content=f"{head}\n{piece}", metadata=dict(metadata))
        for piece in splitter.split_text(post.content)
    ]
