from fastapi import APIRouter

from routes import auth, docs, health, predict

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(predict.router)
api_router.include_router(docs.router)

__all__ = ["api_router"]
