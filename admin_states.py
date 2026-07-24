from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.admin_kb import admin_dashboard_kb
from app.bot.middlewares.admin import IsAdmin

router = Router(name="admin_dashboard")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

DASHBOARD_TEXT = "🛠 <b>Admin Dashboard</b>\n\nChoose a section below."


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(DASHBOARD_TEXT, reply_markup=admin_dashboard_kb())


@router.callback_query(F.data == "admin:home")
async def cb_admin_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(DASHBOARD_TEXT, reply_markup=admin_dashboard_kb())
    await callback.answer()


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()
