"""v1 API routers."""

from fastapi import APIRouter

from app.api.v1.agents import router as agents_router
from app.api.v1.digest import router as digest_router
from app.api.v1.search import router as search_router
from app.api.v1.webhook import router as webhook_router


api_router = APIRouter()
api_router.include_router(webhook_router)
api_router.include_router(digest_router)
api_router.include_router(search_router)
api_router.include_router(agents_router)

__all__ = ["api_router"]
