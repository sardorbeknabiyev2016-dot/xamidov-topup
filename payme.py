from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user_kb import main_menu_kb
from app.infrastructure.repositories.settings_repo import SettingsRepository
from app.logger import get_logger

router = Router(name="start")
logger = get_logger(__name__)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    settings_repo = SettingsRepository(session)
    welcome = await settings_repo.get("welcome_message")
    await message.answer(welcome, reply_markup=main_menu_kb())


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("📋 <b>Main Menu</b>", reply_markup=main_menu_kb())


@router.callback_query(F.data == "menu:home")
async def cb_menu_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("📋 <b>Main Menu</b>", reply_markup=main_menu_kb())
    await callback.answer()
