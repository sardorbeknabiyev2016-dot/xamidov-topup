from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user_kb import support_kb
from app.infrastructure.repositories.settings_repo import SettingsRepository
from app.utils.texts import SUPPORT_TEXT

router = Router(name="support")


async def _support_text_and_kb(session: AsyncSession):
    settings_repo = SettingsRepository(session)
    support_username = await settings_repo.get("support_username")
    text = SUPPORT_TEXT.format(support=f"@{support_username.lstrip('@')}")
    return text, support_kb(support_username)


@router.callback_query(F.data == "menu:support")
async def cb_support(callback: CallbackQuery, session: AsyncSession) -> None:
    text, kb = await _support_text_and_kb(session)
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.message(Command("support"))
async def cmd_support(message: Message, session: AsyncSession) -> None:
    text, kb = await _support_text_and_kb(session)
    await message.answer(text, reply_markup=kb)
