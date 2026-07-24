from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import OrderStatus
from app.infrastructure.repositories.order_repo import OrderRepository
from app.infrastructure.repositories.user_repo import UserRepository


@dataclass
class DashboardStats:
    total_users: int
    total_orders_today: int
    total_orders_week: int
    pending_orders: int
    processing_orders: int
    completed_orders: int
    revenue_today: Decimal
    revenue_week: Decimal
    revenue_total: Decimal


class StatsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.orders = OrderRepository(session)
        self.users = UserRepository(session)

    async def dashboard(self) -> DashboardStats:
        now = dt.datetime.now(dt.timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = now - dt.timedelta(days=7)

        return DashboardStats(
            total_users=await self.users.count(),
            total_orders_today=await self.orders.count_since(today_start),
            total_orders_week=await self.orders.count_since(week_start),
            pending_orders=await self.orders.count_by_status(OrderStatus.PENDING),
            processing_orders=await self.orders.count_by_status(OrderStatus.PROCESSING),
            completed_orders=await self.orders.count_by_status(OrderStatus.COMPLETED),
            revenue_today=await self.orders.revenue_since(today_start),
            revenue_week=await self.orders.revenue_since(week_start),
            revenue_total=await self.orders.total_revenue(),
        )
