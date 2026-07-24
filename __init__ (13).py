from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin_kb import admin_back_kb, broadcast_confirm_kb
from app.bot.middlewares.admin import IsAdmin
from app.bot.states.admin_states import AdminBroadcastStates
from app.logger import get_logger
from app.services.broadcast_service import BroadcastService

router = Router(name="admin_broadcast")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())
logger = get_logger(__name__)


@router.callback_query(F.data == "admin:broadcast")
async def cb_admin_broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminBroadcastStates.waiting_message)
    await callback.message.edit_text(
        "📢 Send the message you want to broadcast to all users.\n\n"
        "It will be sent exactly as plain/HTML text."
    )
    await callback.answer()


@router.message(AdminBroadcastStates.waiting_message)
async def on_broadcast_message(message: Message, state: FSMContext) -> None:
    text = message.html_text or message.text or ""
    if not text.strip():
        await message.answer("⚠️ Please send a non-empty text message.")
        return

    await state.update_data(broadcast_text=text)
    await state.set_state(AdminBroadcastStates.confirm)
    await message.answer(
        f"📢 <b>Preview:</b>\n\n{text}\n\n---\nSend this to all users?",
        reply_markup=broadcast_confirm_kb(),
    )


@router.callback_query(AdminBroadcastStates.confirm, F.data == "admin:broadcast:cancel")
async def cb_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ Broadcast cancelled.", reply_markup=admin_back_kb())
    await callback.answer()


@router.callback_query(AdminBroadcastStates.confirm, F.data == "admin:broadcast:confirm")
async def cb_broadcast_confirm(callback: CallbackQuery, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    data = await state.get_data()
    text = data.get("broadcast_text", "")
    await state.clear()

    await callback.message.edit_text("📢 Sending broadcast, please wait...")
    broadcast_service = BroadcastService(session)
    sent, failed = await broadcast_service.broadcast(bot, text)

    await callback.message.edit_text(
        f"✅ Broadcast finished.\n\nSent: {sent}\nFailed: {failed}",
        reply_markup=admin_back_kb(),
    )
    await callback.answer()
