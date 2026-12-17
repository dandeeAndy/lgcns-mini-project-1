from typing import Annotated

from fastapi import APIRouter, Path

from til_ai.api.dependencies import AppSettingsDep, ChunkTableDep
from til_ai.indexing import service as indexing
from til_ai.indexing.schemas import IndexRequest
from til_ai.schemas import BIGINT_MAX

router = APIRouter(prefix="/index", tags=["index"])


@router.post("", status_code=204)
async def index_post(body: IndexRequest, table: ChunkTableDep, settings: AppSettingsDep) -> None:
    await indexing.index_post(body, table=table, settings=settings)


@router.delete("/{post_id}", status_code=204)
async def delete_post(
    post_id: Annotated[int, Path(ge=1, le=BIGINT_MAX)], table: ChunkTableDep
) -> None:
    await indexing.delete_post(post_id, table=table)
