from __future__ import annotations

import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user_kb import (
    back_to_menu_kb,
    main_menu_kb,
    packages_kb,
    pay_url_kb,
    payment_methods_kb,
)
from app.bot.states.buy_states import BuyStates
from app.domain.enums import PaymentProvider
from app.infrastructure.models import User
from app.logger import get_logger
from app.services.order_service import OrderService
from app.services.product_service import ProductService
from app.services.user_service import UserService
from app.utils.texts import ASK_UID_INVALID, ASK_UID_TEXT, PACKAGES_TEXT, CHOOSE_PAYMENT_TEXT, pay_prompt

router = Router(name="buy")
logger = get_logger(__name__)

UID_PATTERN = re.compile(r"^\d{6,12}$")


@router.callback_query(F.data == "menu:buy")
async def cb_buy_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BuyStates.waiting_uid)
    await callback.message.edit_text(ASK_UID_TEXT, reply_markup=back_to_menu_kb())
    await callback.answer()


@router.message(BuyStates.waiting_uid)
async def on_uid_entered(message: Message, state: FSMContext, session: AsyncSession, db_user: User) -> None:
    uid = (message.text or "").strip()
    if not UID_PATTERN.match(uid):
        await message.answer(ASK_UID_INVALID)
        return

    user_service = UserService(session)
    await user_service.save_game_uid(db_user.id, uid)
    await state.update_data(game_uid=uid)
    await state.set_state(BuyStates.choosing_package)

    product_service = ProductService(session)
    products = await product_service.list_active()
    if not products:
        await message.answer(
            "😔 No diamond packages are available right now. Please check back later.",
            reply_markup=main_menu_kb(),
        )
        await state.clear()
        return

    await message.answer(PACKAGES_TEXT, reply_markup=packages_kb(products))


@router.callback_query(BuyStates.choosing_package, F.data.startswith("package:"))
async def cb_package_chosen(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[1])
    product_service = ProductService(session)
    product = await product_service.get(product_id)
    if not product or not product.is_active:
        await callback.answer("This package is no longer available.", show_alert=True)
        return

    await state.update_data(product_id=product_id)
    await state.set_state(BuyStates.choosing_payment)
    await callback.message.edit_text(
        f"{CHOOSE_PAYMENT_TEXT}\n\n💎 {product.name} — {product.price:.0f} UZS",
        reply_markup=payment_methods_kb(product_id),
    )
    await callback.answer()


@router.callback_query(BuyStates.choosing_payment, F.data.startswith("pay:"))
async def cb_payment_chosen(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession, db_user: User
) -> None:
    _, method, product_id_raw = callback.data.split(":")
    product_id = int(product_id_raw)

    data = await state.get_data()
    game_uid = data.get("game_uid") or db_user.game_uid
    if not game_uid:
        await callback.answer("Session expired, please start again.", show_alert=True)
        await state.clear()
        return

    provider = PaymentProvider.CLICK if method == "click" else PaymentProvider.PAYME
    order_service = OrderService(session)

    try:
        order, pay_url = await order_service.create_order(
            user_id=db_user.id,
            product_id=product_id,
            game_uid=game_uid,
            provider=provider,
        )
    except ValueError as exc:
        await callback.answer(str(exc), show_alert=True)
        return

    order = await order_service.get_order(order.id)  # reload with relations
    await callback.message.edit_text(pay_prompt(order, pay_url), reply_markup=pay_url_kb(pay_url, order.id))
    await callback.answer()
    await state.clear()
    logger.info("Order #%s created for user %s via %s", order.id, db_user.telegram_id, provider.value)
