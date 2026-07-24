from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user_kb import back_to_menu_kb
from app.infrastructure.models import User
from app.infrastructure.repositories.order_repo import OrderRepository
from app.utils.texts import profile_text

router = Router(name="profile")


@router.callback_query(F.data == "menu:profile")
async def cb_profile(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    orders_repo = OrderRepository(session)
    orders = await orders_repo.list_by_user(db_user.id, limit=1000)
    await callback.message.edit_text(profile_text(db_user, len(orders)), reply_markup=back_to_menu_kb())
    await callback.answer()
