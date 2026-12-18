"""Spring만 부르는 `/internal` 경로를 묶는다. 이 아래에 넣은 라우터는 모두 내부 토큰을 검사한다."""

from fastapi import APIRouter, Depends

from til_ai.api.dependencies import verify_internal_token
from til_ai.api.routes import chat, index

router = APIRouter(prefix="/internal", dependencies=[Depends(verify_internal_token)])
router.include_router(chat.router)
router.include_router(index.router)
