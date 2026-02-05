import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import config
from app.database.core import init_db
from app.bot_user.router import setup_user_routers
from app.bot_admin.router import setup_admin_routers
from app.utils.middleware import UserTrackingMiddleware
from app.utils.logger import setup_logger


async def main():
    setup_logger()
    logging.info("Starting bots...")

    if not config:
        logging.error("Config not loaded. Exiting.")
        return

    await init_db()

    user_bot = Bot(token=config.user_bot_token)
    admin_bot = Bot(token=config.admin_bot_token)

    user_dp = Dispatcher(storage=MemoryStorage())
    admin_dp = Dispatcher(storage=MemoryStorage())

    # Register Middlewares
    user_dp.message.middleware(UserTrackingMiddleware())
    admin_dp.message.middleware(UserTrackingMiddleware())

    user_dp.include_router(setup_user_routers())
    admin_dp.include_router(setup_admin_routers())

    await asyncio.gather(
        user_dp.start_polling(user_bot), admin_dp.start_polling(admin_bot)
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped")
