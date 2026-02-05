import logging
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from app.database.core import register_user

logger = logging.getLogger("UserActivity")


class UserTrackingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        if isinstance(event, Message) and event.from_user:
            # Register user
            await register_user(
                tg_id=event.from_user.id,
                username=event.from_user.username
            )
            # Log command/message
            user_info = f"ID: {event.from_user.id}"
            if event.from_user.username:
                user_info += f" (@{event.from_user.username})"

            logger.info(f"User {user_info} sent message/command: {event.text}")

        return await handler(event, data)
