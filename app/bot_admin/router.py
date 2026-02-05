from aiogram import Router
from app.bot_admin.handlers.admin_routes import router as admin_router


def setup_admin_routers() -> Router:
    r = Router()
    r.include_router(admin_router)
    return r
