from __future__ import annotations

import asyncio

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.repositories.user_repo import UserRepository
from app.logger import get_logger

logger = get_logger(__name__)


class BroadcastService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def broadcast(self, bot: Bot, text: str) -> tuple[int, int]:
        """Send `text` to every non-banned user. Returns (sent, failed)."""
        telegram_ids = await self.users.list_active_telegram_ids()
        sent, failed = 0, 0

        for telegram_id in telegram_ids:
            try:
                await bot.send_message(telegram_id, text)
                sent += 1
            except TelegramRetryAfter as exc:
                await asyncio.sleep(exc.retry_after)
                try:
                    await bot.send_message(telegram_id, text)
                    sent += 1
                except Exception:
                    failed += 1
            except TelegramForbiddenError:
                failed += 1
            except Exception as exc:  # noqa: BLE001
                logger.warning("Broadcast failed for %s: %s", telegram_id, exc)
                failed += 1
            await asyncio.sleep(0.05)  # stay well under Telegram rate limits

        return sent, failed
