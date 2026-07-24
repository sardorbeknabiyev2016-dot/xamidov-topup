from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin_kb import admin_back_kb
from app.bot.middlewares.admin import IsAdmin
from app.services.stats_service import StatsService

router = Router(name="admin_statistics")
router.callback_query.filter(IsAdmin())


@router.callback_query(F.data == "admin:stats")
async def cb_admin_stats(callback: CallbackQuery, session: AsyncSession) -> None:
    stats_service = StatsService(session)
    stats = await stats_service.dashboard()

    text = (
        "📊 <b>Statistics</b>\n\n"
        f"👥 Total users: {stats.total_users}\n\n"
        f"🧾 Orders today: {stats.total_orders_today}\n"
        f"🧾 Orders (7 days): {stats.total_orders_week}\n\n"
        f"⏳ Pending: {stats.pending_orders}\n"
        f"🔄 Processing: {stats.processing_orders}\n"
        f"✅ Completed: {stats.completed_orders}\n\n"
        f"💰 Revenue today: {stats.revenue_today:.0f} UZS\n"
        f"💰 Revenue (7 days): {stats.revenue_week:.0f} UZS\n"
        f"💰 Revenue total: {stats.revenue_total:.0f} UZS"
    )

    await callback.message.edit_text(text, reply_markup=admin_back_kb())
    await callback.answer()
