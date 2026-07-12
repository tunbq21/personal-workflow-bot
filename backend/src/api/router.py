from fastapi import APIRouter
from src.api.routers import tasks, chat, pins, settings, tools

api_router = APIRouter()

api_router.include_router(tasks.router)
api_router.include_router(chat.router)
api_router.include_router(pins.router)
api_router.include_router(settings.router)
api_router.include_router(tools.router)
