from __future__ import annotations

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.keyboards.admin_kb import order_action_kb
from app.config import settings
from app.infrastructure.models import Order
from app.logger import get_logger
from app.utils.texts import order_summary

logger = get_logger(__name__)


def _bot() -> Bot:
    return Bot(token=settings.bot.token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


async def notify_user_payment_received(order: Order) -> None:
    bot = _bot()
    try:
        await bot.send_message(
            order.user.telegram_id,
            f"💳 <b>Payment received for order #{order.id}!</b>\n\n"
            f"Your order is now being processed by our team. "
            f"You'll be notified as soon as your diamonds are delivered.",
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to notify user for order #%s: %s", order.id, exc)
    finally:
        await bot.session.close()


async def notify_admin_new_paid_order(order: Order) -> tuple[int, int] | None:
    """Send the order card with action buttons to the admin group/user. Returns (chat_id, message_id)."""
    bot = _bot()
    text = "🆕 <b>New paid order!</b>\n\n" + order_summary(order, for_admin=True)

    targets: list[int] = []
    if settings.bot.admin_group_id:
        targets.append(settings.bot.admin_group_id)
    else:
        targets.extend(settings.bot.admin_ids)

    result: tuple[int, int] | None = None
    try:
        for chat_id in targets:
            try:
                message = await bot.send_message(chat_id, text, reply_markup=order_action_kb(order.id))
                if result is None:
                    result = (message.chat.id, message.message_id)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to notify admin chat %s for order #%s: %s", chat_id, order.id, exc)
    finally:
        await bot.session.close()

    return result
