from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import settings


class IsAdmin(BaseFilter):
    """aiogram filter: only lets the update through if the user is a bot admin."""

    async def __call__(self, event, db_user=None, **kwargs: Any) -> bool:
        if db_user is not None and (db_user.is_admin or db_user.telegram_id in settings.bot.admin_ids):
            return True
        tg_user = event.from_user
        return bool(tg_user and tg_user.id in settings.bot.admin_ids)


class BannedUserMiddleware(BaseMiddleware):
    """Silently drops updates from banned users."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        db_user = data.get("db_user")
        if db_user is not None and getattr(db_user, "is_banned", False):
            if isinstance(event, CallbackQuery):
                await event.answer("🚫 You are banned from using this bot.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("🚫 You are banned from using this bot.")
            return None
        return await handler(event, data)


def is_admin_id(telegram_id: int) -> bool:
    return telegram_id in settings.bot.admin_ids
