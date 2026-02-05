from aiogram import Router
from app.bot_user.handlers.user_routes import router as user_router


def setup_user_routers() -> Router:
    r = Router()
    r.include_router(user_router)
    return r
