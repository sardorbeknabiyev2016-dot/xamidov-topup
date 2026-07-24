from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.models import Setting

DEFAULT_SETTINGS = {
    "support_username": "support",
    "welcome_message": (
        "👋 Welcome to <b>Free Fire Diamond Top-Up</b>!\n\n"
        "Buy diamonds instantly and safely. Choose an option below to get started."
    ),
    "maintenance_mode": "false",
}


class SettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, key: str, default: str | None = None) -> str | None:
        setting = await self.session.get(Setting, key)
        if setting:
            return setting.value
        return default if default is not None else DEFAULT_SETTINGS.get(key)

    async def set(self, key: str, value: str) -> Setting:
        setting = await self.session.get(Setting, key)
        if setting:
            setting.value = value
        else:
            setting = Setting(key=key, value=value)
            self.session.add(setting)
        await self.session.flush()
        return setting

    async def list_all(self) -> dict[str, str]:
        stmt = select(Setting)
        result = await self.session.execute(stmt)
        stored = {row.key: row.value for row in result.scalars().all()}
        merged = dict(DEFAULT_SETTINGS)
        merged.update(stored)
        return merged
