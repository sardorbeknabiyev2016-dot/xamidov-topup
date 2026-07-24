from __future__ import annotations

from decimal import Decimal, InvalidOperation

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin_kb import admin_back_kb, product_detail_kb, products_admin_kb
from app.bot.middlewares.admin import IsAdmin
from app.bot.states.admin_states import AdminProductStates
from app.services.product_service import ProductService

router = Router(name="admin_products")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _product_text(product) -> str:
    status = "🟢 Active" if product.is_active else "🔴 Inactive"
    return (
        f"💎 <b>{product.name}</b>\n"
        f"Diamonds: {product.diamonds}\n"
        f"Price: {product.price:.0f} UZS\n"
        f"Status: {status}"
    )


@router.callback_query(F.data == "admin:products")
async def cb_admin_products(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await state.clear()
    product_service = ProductService(session)
    products = await product_service.list_all()
    await callback.message.edit_text(
        "💎 <b>Diamond Packages</b>\n\nTap a package to edit, or add a new one.",
        reply_markup=products_admin_kb(products),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:product:view:"))
async def cb_admin_product_view(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[3])
    product_service = ProductService(session)
    product = await product_service.get(product_id)
    if not product:
        await callback.answer("Package not found.", show_alert=True)
        return
    await callback.message.edit_text(_product_text(product), reply_markup=product_detail_kb(product))
    await callback.answer()


@router.callback_query(F.data.startswith("admin:product:toggle:"))
async def cb_admin_product_toggle(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[3])
    product_service = ProductService(session)
    product = await product_service.toggle_active(product_id)
    if not product:
        await callback.answer("Package not found.", show_alert=True)
        return
    await callback.message.edit_text(_product_text(product), reply_markup=product_detail_kb(product))
    await callback.answer("Updated.")


@router.callback_query(F.data.startswith("admin:product:delete:"))
async def cb_admin_product_delete(callback: CallbackQuery, session: AsyncSession) -> None:
    product_id = int(callback.data.split(":")[3])
    product_service = ProductService(session)
    await product_service.delete(product_id)
    products = await product_service.list_all()
    await callback.message.edit_text(
        "🗑 Package deleted.\n\n💎 <b>Diamond Packages</b>",
        reply_markup=products_admin_kb(products),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:product:price:"))
async def cb_admin_product_price_start(callback: CallbackQuery, state: FSMContext) -> None:
    product_id = int(callback.data.split(":")[3])
    await state.update_data(product_id=product_id)
    await state.set_state(AdminProductStates.waiting_new_price)
    await callback.message.edit_text("💰 Send the new price in UZS (numbers only, e.g. 25000).")
    await callback.answer()


@router.message(AdminProductStates.waiting_new_price)
async def on_new_price(message: Message, state: FSMContext, session: AsyncSession) -> None:
    try:
        price = Decimal((message.text or "").strip().replace(",", ""))
        if price <= 0:
            raise InvalidOperation
    except InvalidOperation:
        await message.answer("⚠️ Please send a valid positive number, e.g. 25000")
        return

    data = await state.get_data()
    product_id = data["product_id"]
    product_service = ProductService(session)
    product = await product_service.update_price(product_id, price)
    await state.clear()

    if not product:
        await message.answer("Package not found.")
        return

    await message.answer(f"✅ Price updated to {price:.0f} UZS.", reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin:product:add")
async def cb_admin_product_add_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminProductStates.waiting_name)
    await callback.message.edit_text("➕ Send the package name, e.g. '100 Diamonds'.")
    await callback.answer()


@router.message(AdminProductStates.waiting_name)
async def on_product_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer("⚠️ Please send a valid name.")
        return
    await state.update_data(name=name)
    await state.set_state(AdminProductStates.waiting_diamonds)
    await message.answer("💎 Send the number of diamonds this package gives, e.g. 100.")


@router.message(AdminProductStates.waiting_diamonds)
async def on_product_diamonds(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit() or int(text) <= 0:
        await message.answer("⚠️ Please send a valid positive integer.")
        return
    await state.update_data(diamonds=int(text))
    await state.set_state(AdminProductStates.waiting_price)
    await message.answer("💰 Send the price in UZS, e.g. 25000.")


@router.message(AdminProductStates.waiting_price)
async def on_product_price(message: Message, state: FSMContext, session: AsyncSession) -> None:
    try:
        price = Decimal((message.text or "").strip().replace(",", ""))
        if price <= 0:
            raise InvalidOperation
    except InvalidOperation:
        await message.answer("⚠️ Please send a valid positive number, e.g. 25000")
        return

    data = await state.get_data()
    product_service = ProductService(session)
    product = await product_service.create(name=data["name"], diamonds=data["diamonds"], price=price)
    await state.clear()

    await message.answer(
        f"✅ Package created:\n\n{_product_text(product)}",
        reply_markup=admin_back_kb(),
    )
