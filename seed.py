from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin_kb import admin_back_kb, order_action_kb, orders_admin_list_kb
from app.bot.middlewares.admin import IsAdmin
from app.bot.states.admin_states import AdminOrderStates
from app.domain.enums import OrderStatus
from app.infrastructure.repositories.order_repo import OrderRepository
from app.logger import get_logger
from app.services.order_service import OrderService
from app.utils.texts import order_summary

router = Router(name="admin_orders")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())
logger = get_logger(__name__)

PAGE_SIZE = 8


@router.callback_query(F.data.startswith("admin:orders:"))
async def cb_admin_orders_list(callback: CallbackQuery, session: AsyncSession) -> None:
    page = int(callback.data.split(":")[2])
    orders_repo = OrderRepository(session)
    orders = await orders_repo.list_recent(offset=page * PAGE_SIZE, limit=PAGE_SIZE + 1)
    has_next = len(orders) > PAGE_SIZE
    orders = orders[:PAGE_SIZE]

    if not orders and page == 0:
        await callback.message.edit_text("🧾 No orders yet.", reply_markup=admin_back_kb())
        await callback.answer()
        return

    await callback.message.edit_text(
        "🧾 <b>Recent Orders</b>",
        reply_markup=orders_admin_list_kb(orders, page, has_next),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:order:view:"))
async def cb_admin_order_view(callback: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(callback.data.split(":")[3])
    orders_repo = OrderRepository(session)
    order = await orders_repo.get_by_id(order_id)
    if not order:
        await callback.answer("Order not found.", show_alert=True)
        return

    kb = order_action_kb(order.id) if order.status in (
        OrderStatus.PAID,
        OrderStatus.PROCESSING,
        OrderStatus.PENDING,
    ) else admin_back_kb()

    await callback.message.edit_text(order_summary(order, for_admin=True), reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:order:sent:"))
async def cb_admin_order_sent(callback: CallbackQuery, session: AsyncSession, bot: Bot) -> None:
    order_id = int(callback.data.split(":")[3])
    order_service = OrderService(session)
    order = await order_service.complete_order(order_id)
    if not order:
        await callback.answer("Order not found.", show_alert=True)
        return

    order = await order_service.get_order(order_id)  # reload with relations

    try:
        await bot.send_message(
            order.user.telegram_id,
            f"✅ <b>Diamonds delivered!</b>\n\n"
            f"Your order <b>#{order.id}</b> ({order.product.name}) has been fulfilled.\n"
            f"Enjoy your diamonds! 💎",
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not notify user for order #%s: %s", order.id, exc)

    await callback.message.edit_text(
        order_summary(order, for_admin=True) + "\n\n✅ <i>Marked as delivered by admin.</i>",
        reply_markup=admin_back_kb(),
    )
    await callback.answer("Marked as delivered ✅")


@router.callback_query(F.data.startswith("admin:order:cancel:"))
async def cb_admin_order_cancel_start(callback: CallbackQuery, state: FSMContext) -> None:
    order_id = int(callback.data.split(":")[3])
    await state.update_data(cancel_order_id=order_id)
    await state.set_state(AdminOrderStates.waiting_cancel_reason)
    await callback.message.edit_text(
        f"❌ Cancelling order #{order_id}.\n\nPlease send a reason (or /skip to cancel without a reason)."
    )
    await callback.answer()


async def _do_cancel(message: Message, state: FSMContext, session: AsyncSession, bot: Bot, reason: str | None) -> None:
    data = await state.get_data()
    order_id = data.get("cancel_order_id")
    await state.clear()
    if not order_id:
        await message.answer("No order selected.")
        return

    order_service = OrderService(session)
    order = await order_service.cancel_order(order_id, reason=reason)
    if not order:
        await message.answer("Order not found.")
        return

    order = await order_service.get_order(order_id)

    try:
        note = f"\nReason: {reason}" if reason else ""
        await bot.send_message(
            order.user.telegram_id,
            f"❌ <b>Order #{order.id} was cancelled.</b>{note}\n\n"
            "If you believe this is a mistake, please contact support.",
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not notify user for order #%s: %s", order.id, exc)

    await message.answer(f"❌ Order #{order.id} cancelled and user notified.")


@router.message(AdminOrderStates.waiting_cancel_reason, F.text == "/skip")
async def admin_cancel_no_reason(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    await _do_cancel(message, state, session, bot, reason=None)


@router.message(AdminOrderStates.waiting_cancel_reason)
async def admin_cancel_with_reason(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    await _do_cancel(message, state, session, bot, reason=(message.text or "").strip())
