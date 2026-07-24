from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.infrastructure.models import Order, Product


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💎 Buy Diamonds", callback_data="menu:buy")
    builder.button(text="👤 Profile", callback_data="menu:profile")
    builder.button(text="🧾 Order History", callback_data="menu:orders")
    builder.button(text="🆘 Support", callback_data="menu:support")
    builder.adjust(1)
    return builder.as_markup()


def back_to_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Back to Menu", callback_data="menu:home")
    return builder.as_markup()


def packages_kb(products: list[Product]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for product in products:
        builder.button(
            text=f"💎 {product.name} — {product.price:.0f} UZS",
            callback_data=f"package:{product.id}",
        )
    builder.button(text="⬅️ Back to Menu", callback_data="menu:home")
    builder.adjust(1)
    return builder.as_markup()


def payment_methods_kb(product_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Click", callback_data=f"pay:click:{product_id}")
    builder.button(text="💳 Payme", callback_data=f"pay:payme:{product_id}")
    builder.button(text="⬅️ Back", callback_data="menu:buy")
    builder.adjust(1)
    return builder.as_markup()


def pay_url_kb(pay_url: str, order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💳 Pay Now", url=pay_url))
    builder.row(InlineKeyboardButton(text="⬅️ Back to Menu", callback_data="menu:home"))
    return builder.as_markup()


def orders_list_kb(orders: list[Order], page: int, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for order in orders:
        builder.button(
            text=f"#{order.id} — {order.product.name} ({order.status})",
            callback_data=f"order:view:{order.id}",
        )
    builder.adjust(1)

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Prev", callback_data=f"orders:page:{page - 1}"))
    if has_next:
        nav_row.append(InlineKeyboardButton(text="Next ➡️", callback_data=f"orders:page:{page + 1}"))
    if nav_row:
        builder.row(*nav_row)

    builder.row(InlineKeyboardButton(text="⬅️ Back to Menu", callback_data="menu:home"))
    return builder.as_markup()


def support_kb(support_username: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    handle = support_username.lstrip("@")
    builder.row(InlineKeyboardButton(text="💬 Contact Support", url=f"https://t.me/{handle}"))
    builder.row(InlineKeyboardButton(text="⬅️ Back to Menu", callback_data="menu:home"))
    return builder.as_markup()
