from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser

from app.db.session import SessionFactory
from app.services.user_service import UserService


class DbSessionMiddleware(BaseMiddleware):
    """Opens one DB session per update, registers/updates the user, and injects both."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with SessionFactory() as session:
            data["session"] = session

            tg_user: TgUser | None = data.get("event_from_user")
            if tg_user is not None:
                user_service = UserService(session)
                user, _ = await user_service.register(
                    telegram_id=tg_user.id,
                    username=tg_user.username,
                    full_name=tg_user.full_name or "",
                )
                data["db_user"] = user

            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise
