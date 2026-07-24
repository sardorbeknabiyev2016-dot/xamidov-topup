from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.infrastructure.models import User
from app.infrastructure.repositories.user_repo import UserRepository


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def register(self, telegram_id: int, username: str | None, full_name: str) -> tuple[User, bool]:
        is_admin = telegram_id in settings.bot.admin_ids
        return await self.users.get_or_create(telegram_id, username, full_name, is_admin=is_admin)

    def is_admin(self, user: User) -> bool:
        return user.is_admin or user.telegram_id in settings.bot.admin_ids

    async def save_game_uid(self, user_id: int, game_uid: str) -> None:
        await self.users.set_game_uid(user_id, game_uid)
