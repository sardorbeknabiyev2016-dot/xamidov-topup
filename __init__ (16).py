from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user_kb import back_to_menu_kb, orders_list_kb
from app.infrastructure.models import User
from app.infrastructure.repositories.order_repo import OrderRepository
from app.utils.texts import order_summary

router = Router(name="orders")

PAGE_SIZE = 6


async def _render_orders_page(callback: CallbackQuery, session: AsyncSession, db_user: User, page: int) -> None:
    orders_repo = OrderRepository(session)
    orders = await orders_repo.list_by_user(db_user.id, offset=page * PAGE_SIZE, limit=PAGE_SIZE + 1)
    has_next = len(orders) > PAGE_SIZE
    orders = orders[:PAGE_SIZE]

    if not orders and page == 0:
        await callback.message.edit_text(
            "🧾 You don't have any orders yet.\n\nTap 💎 Buy Diamonds to place your first order!",
            reply_markup=back_to_menu_kb(),
        )
        return

    await callback.message.edit_text(
        "🧾 <b>Your Order History</b>\n\nTap an order to see details.",
        reply_markup=orders_list_kb(orders, page, has_next),
    )


@router.callback_query(F.data == "menu:orders")
async def cb_orders_home(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    await _render_orders_page(callback, session, db_user, page=0)
    await callback.answer()


@router.callback_query(F.data.startswith("orders:page:"))
async def cb_orders_page(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    page = int(callback.data.split(":")[2])
    await _render_orders_page(callback, session, db_user, page=page)
    await callback.answer()


@router.callback_query(F.data.startswith("order:view:"))
async def cb_order_view(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    order_id = int(callback.data.split(":")[2])
    orders_repo = OrderRepository(session)
    order = await orders_repo.get_by_id(order_id)

    if not order or order.user_id != db_user.id:
        await callback.answer("Order not found.", show_alert=True)
        return

    await callback.message.edit_text(order_summary(order), reply_markup=back_to_menu_kb())
    await callback.answer()
