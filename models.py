from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        telegram_id: int,
        username: str | None,
        full_name: str,
        is_admin: bool = False,
    ) -> tuple[User, bool]:
        user = await self.get_by_telegram_id(telegram_id)
        if user:
            changed = False
            if user.username != username:
                user.username = username
                changed = True
            if user.full_name != full_name:
                user.full_name = full_name
                changed = True
            if changed:
                await self.session.flush()
            return user, False

        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            is_admin=is_admin,
        )
        self.session.add(user)
        await self.session.flush()
        return user, True

    async def set_game_uid(self, user_id: int, game_uid: str) -> None:
        user = await self.get_by_id(user_id)
        if user:
            user.game_uid = game_uid
            await self.session.flush()

    async def list_all(self, offset: int = 0, limit: int = 20) -> list[User]:
        stmt = select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count(self) -> int:
        result = await self.session.execute(select(func.count()).select_from(User))
        return int(result.scalar_one())

    async def set_banned(self, user_id: int, banned: bool) -> None:
        user = await self.get_by_id(user_id)
        if user:
            user.is_banned = banned
            await self.session.flush()

    async def list_active_telegram_ids(self) -> list[int]:
        stmt = select(User.telegram_id).where(User.is_banned.is_(False))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
