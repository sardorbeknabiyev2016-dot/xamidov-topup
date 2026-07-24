from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin_kb import admin_back_kb, settings_kb
from app.bot.middlewares.admin import IsAdmin
from app.bot.states.admin_states import AdminSettingsStates
from app.infrastructure.repositories.settings_repo import SettingsRepository

router = Router(name="admin_settings")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin:settings")
async def cb_admin_settings(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await state.clear()
    settings_repo = SettingsRepository(session)
    current = await settings_repo.list_all()
    text = (
        "⚙️ <b>Settings</b>\n\n"
        f"Support username: @{current['support_username']}\n\n"
        f"Welcome message:\n{current['welcome_message']}"
    )
    await callback.message.edit_text(text, reply_markup=settings_kb())
    await callback.answer()


@router.callback_query(F.data == "admin:settings:support")
async def cb_settings_support_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminSettingsStates.waiting_support_username)
    await callback.message.edit_text("🆘 Send the new support Telegram username (without @).")
    await callback.answer()


@router.message(AdminSettingsStates.waiting_support_username)
async def on_support_username(message: Message, state: FSMContext, session: AsyncSession) -> None:
    username = (message.text or "").strip().lstrip("@")
    if not username:
        await message.answer("⚠️ Please send a valid username.")
        return
    settings_repo = SettingsRepository(session)
    await settings_repo.set("support_username", username)
    await state.clear()
    await message.answer(f"✅ Support username updated to @{username}.", reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin:settings:welcome")
async def cb_settings_welcome_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminSettingsStates.waiting_welcome_message)
    await callback.message.edit_text("💬 Send the new welcome message (HTML allowed).")
    await callback.answer()


@router.message(AdminSettingsStates.waiting_welcome_message)
async def on_welcome_message(message: Message, state: FSMContext, session: AsyncSession) -> None:
    text = message.html_text or message.text or ""
    if not text.strip():
        await message.answer("⚠️ Please send a non-empty message.")
        return
    settings_repo = SettingsRepository(session)
    await settings_repo.set("welcome_message", text)
    await state.clear()
    await message.answer("✅ Welcome message updated.", reply_markup=admin_back_kb())
