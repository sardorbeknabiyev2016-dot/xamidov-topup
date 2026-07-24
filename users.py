from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.infrastructure.models import Order, Product


def admin_dashboard_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🧾 Orders", callback_data="admin:orders:0")
    builder.button(text="👥 Users", callback_data="admin:users:0")
    builder.button(text="💎 Products & Prices", callback_data="admin:products")
    builder.button(text="📊 Statistics", callback_data="admin:stats")
    builder.button(text="📢 Broadcast", callback_data="admin:broadcast")
    builder.button(text="⚙️ Settings", callback_data="admin:settings")
    builder.adjust(2)
    return builder.as_markup()


def admin_back_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Back to Admin Menu", callback_data="admin:home")
    return builder.as_markup()


def order_action_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Diamonds Sent", callback_data=f"admin:order:sent:{order_id}")
    builder.button(text="❌ Cancel Order", callback_data=f"admin:order:cancel:{order_id}")
    builder.adjust(2)
    return builder.as_markup()


def order_final_kb(order_id: int) -> InlineKeyboardMarkup:
    """Shown after an order has been resolved (no more actions available)."""
    builder = InlineKeyboardBuilder()
    builder.button(text=f"Order #{order_id} resolved", callback_data="noop")
    return builder.as_markup()


def orders_admin_list_kb(orders: list[Order], page: int, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for order in orders:
        builder.button(
            text=f"#{order.id} · {order.status} · {order.amount:.0f} UZS",
            callback_data=f"admin:order:view:{order.id}",
        )
    builder.adjust(1)

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Prev", callback_data=f"admin:orders:{page - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton(text="Next ➡️", callback_data=f"admin:orders:{page + 1}"))
    if nav:
        builder.row(*nav)

    builder.row(InlineKeyboardButton(text="⬅️ Back to Admin Menu", callback_data="admin:home"))
    return builder.as_markup()


def users_admin_list_kb(users, page: int, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for user in users:
        label = f"@{user.username}" if user.username else user.full_name or str(user.telegram_id)
        ban_label = "🔓 Unban" if user.is_banned else "🚫 Ban"
        builder.row(
            InlineKeyboardButton(text=label, callback_data="noop"),
            InlineKeyboardButton(text=ban_label, callback_data=f"admin:user:ban:{user.id}"),
        )

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Prev", callback_data=f"admin:users:{page - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton(text="Next ➡️", callback_data=f"admin:users:{page + 1}"))
    if nav:
        builder.row(*nav)

    builder.row(InlineKeyboardButton(text="⬅️ Back to Admin Menu", callback_data="admin:home"))
    return builder.as_markup()


def products_admin_kb(products: list[Product]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for product in products:
        status = "🟢" if product.is_active else "🔴"
        builder.row(
            InlineKeyboardButton(
                text=f"{status} {product.name} — {product.price:.0f} UZS",
                callback_data=f"admin:product:view:{product.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="➕ Add Package", callback_data="admin:product:add"))
    builder.row(InlineKeyboardButton(text="⬅️ Back to Admin Menu", callback_data="admin:home"))
    return builder.as_markup()


def product_detail_kb(product: Product) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    toggle_label = "🔴 Deactivate" if product.is_active else "🟢 Activate"
    builder.button(text="💰 Change Price", callback_data=f"admin:product:price:{product.id}")
    builder.button(text=toggle_label, callback_data=f"admin:product:toggle:{product.id}")
    builder.button(text="🗑 Delete", callback_data=f"admin:product:delete:{product.id}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Back", callback_data="admin:products"))
    return builder.as_markup()


def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Send", callback_data="admin:broadcast:confirm")
    builder.button(text="❌ Cancel", callback_data="admin:broadcast:cancel")
    builder.adjust(2)
    return builder.as_markup()


def settings_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🆘 Support Username", callback_data="admin:settings:support")
    builder.button(text="💬 Welcome Message", callback_data="admin:settings:welcome")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Back to Admin Menu", callback_data="admin:home"))
    return builder.as_markup()
