from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.enums import OrderStatus, PaymentProvider
from app.infrastructure.models import Order, PaymentTransaction


class OrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, order_id: int) -> Order | None:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.user), selectinload(Order.product))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: int,
        product_id: int,
        game_uid: str,
        amount: Decimal,
        currency: str,
        provider: PaymentProvider,
    ) -> Order:
        order = Order(
            user_id=user_id,
            product_id=product_id,
            game_uid=game_uid,
            amount=amount,
            currency=currency,
            provider=provider,
            status=OrderStatus.PENDING,
        )
        self.session.add(order)
        await self.session.flush()
        return order

    async def set_status(self, order_id: int, status: OrderStatus) -> Order | None:
        order = await self.session.get(Order, order_id)
        if not order:
            return None
        order.status = status
        if status == OrderStatus.PAID:
            order.paid_at = dt.datetime.now(dt.timezone.utc)
        if status == OrderStatus.COMPLETED:
            order.completed_at = dt.datetime.now(dt.timezone.utc)
        await self.session.flush()
        return order

    async def set_admin_message(self, order_id: int, chat_id: int, message_id: int) -> None:
        order = await self.session.get(Order, order_id)
        if order:
            order.admin_message_chat_id = chat_id
            order.admin_message_id = message_id
            await self.session.flush()

    async def set_admin_comment(self, order_id: int, comment: str) -> None:
        order = await self.session.get(Order, order_id)
        if order:
            order.admin_comment = comment
            await self.session.flush()

    async def list_by_user(self, user_id: int, offset: int = 0, limit: int = 10) -> list[Order]:
        stmt = (
            select(Order)
            .where(Order.user_id == user_id)
            .options(selectinload(Order.product))
            .order_by(Order.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_status(self, status: OrderStatus, offset: int = 0, limit: int = 20) -> list[Order]:
        stmt = (
            select(Order)
            .where(Order.status == status)
            .options(selectinload(Order.user), selectinload(Order.product))
            .order_by(Order.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_recent(self, offset: int = 0, limit: int = 20) -> list[Order]:
        stmt = (
            select(Order)
            .options(selectinload(Order.user), selectinload(Order.product))
            .order_by(Order.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_status(self, status: OrderStatus) -> int:
        stmt = select(func.count()).select_from(Order).where(Order.status == status)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def total_revenue(self) -> Decimal:
        stmt = select(func.coalesce(func.sum(Order.amount), 0)).where(
            Order.status.in_([OrderStatus.PAID, OrderStatus.PROCESSING, OrderStatus.COMPLETED])
        )
        result = await self.session.execute(stmt)
        return Decimal(result.scalar_one())

    async def revenue_since(self, since: dt.datetime) -> Decimal:
        stmt = select(func.coalesce(func.sum(Order.amount), 0)).where(
            Order.status.in_([OrderStatus.PAID, OrderStatus.PROCESSING, OrderStatus.COMPLETED]),
            Order.created_at >= since,
        )
        result = await self.session.execute(stmt)
        return Decimal(result.scalar_one())

    async def count_since(self, since: dt.datetime) -> int:
        stmt = select(func.count()).select_from(Order).where(Order.created_at >= since)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    # --- payment transactions ---

    async def get_transaction(self, provider: PaymentProvider, provider_tx_id: str) -> PaymentTransaction | None:
        stmt = select(PaymentTransaction).where(
            PaymentTransaction.provider == provider,
            PaymentTransaction.provider_transaction_id == provider_tx_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_transaction(
        self,
        order_id: int,
        provider: PaymentProvider,
        provider_tx_id: str,
        amount: Decimal,
    ) -> PaymentTransaction:
        tx = PaymentTransaction(
            order_id=order_id,
            provider=provider,
            provider_transaction_id=provider_tx_id,
            amount=amount,
        )
        self.session.add(tx)
        await self.session.flush()
        return tx

    async def update_transaction_state(
        self,
        tx: PaymentTransaction,
        state,
        performed_at: dt.datetime | None = None,
        cancelled_at: dt.datetime | None = None,
        reason: int | None = None,
    ) -> PaymentTransaction:
        tx.state = state
        if performed_at:
            tx.performed_at = performed_at
        if cancelled_at:
            tx.cancelled_at = cancelled_at
        if reason is not None:
            tx.reason = reason
        await self.session.flush()
        return tx
