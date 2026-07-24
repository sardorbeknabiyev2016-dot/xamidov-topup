from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import OrderStatus, PaymentProvider, TransactionState
from app.infrastructure.models import Order, PaymentTransaction
from app.infrastructure.repositories.order_repo import OrderRepository
from app.infrastructure.repositories.product_repo import ProductRepository
from app.logger import get_logger
from app.payments.click import ClickError, click_provider
from app.payments.payme import PaymeErrorCode, payme_provider

logger = get_logger(__name__)


class OrderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.orders = OrderRepository(session)
        self.products = ProductRepository(session)

    async def create_order(
        self,
        user_id: int,
        product_id: int,
        game_uid: str,
        provider: PaymentProvider,
    ) -> tuple[Order, str]:
        product = await self.products.get_by_id(product_id)
        if not product or not product.is_active:
            raise ValueError("Selected product is not available")

        order = await self.orders.create(
            user_id=user_id,
            product_id=product_id,
            game_uid=game_uid,
            amount=product.price,
            currency="UZS",
            provider=provider,
        )

        if provider == PaymentProvider.CLICK:
            pay_url = click_provider.build_pay_url(order.id, order.amount)
        elif provider == PaymentProvider.PAYME:
            pay_url = payme_provider.build_pay_url(order.id, order.amount)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

        return order, pay_url

    async def get_order(self, order_id: int) -> Order | None:
        return await self.orders.get_by_id(order_id)

    async def mark_admin_notified(self, order_id: int, chat_id: int, message_id: int) -> None:
        await self.orders.set_admin_message(order_id, chat_id, message_id)
        await self.orders.set_status(order_id, OrderStatus.PROCESSING)

    async def complete_order(self, order_id: int) -> Order | None:
        return await self.orders.set_status(order_id, OrderStatus.COMPLETED)

    async def cancel_order(self, order_id: int, reason: str | None = None) -> Order | None:
        if reason:
            await self.orders.set_admin_comment(order_id, reason)
        return await self.orders.set_status(order_id, OrderStatus.CANCELLED)

    # ------------------------------------------------------------------
    # Click Merchant API handlers
    # ------------------------------------------------------------------

    async def click_prepare(
        self,
        click_trans_id: str,
        merchant_trans_id: str,
        amount: Decimal,
    ) -> tuple[int, str, int | None]:
        """Returns (error_code, error_note, merchant_prepare_id)."""
        try:
            order_id = int(merchant_trans_id)
        except ValueError:
            return ClickError.ERROR_IN_REQUEST, "Invalid merchant_trans_id", None

        order = await self.orders.get_by_id(order_id)
        if not order:
            return ClickError.USER_NOT_FOUND, "Order not found", None

        if order.status in (OrderStatus.CANCELLED, OrderStatus.FAILED):
            return ClickError.TRANSACTION_CANCELLED, "Order was cancelled", None

        if Decimal(amount) != Decimal(order.amount):
            return ClickError.INVALID_AMOUNT, "Amount mismatch", None

        existing = await self.orders.get_transaction(PaymentProvider.CLICK, click_trans_id)
        if not existing:
            await self.orders.create_transaction(
                order_id=order.id,
                provider=PaymentProvider.CLICK,
                provider_tx_id=click_trans_id,
                amount=Decimal(amount),
            )

        return ClickError.SUCCESS, "Success", order.id

    async def click_complete(
        self,
        click_trans_id: str,
        merchant_trans_id: str,
        amount: Decimal,
        error: int,
    ) -> tuple[int, str]:
        try:
            order_id = int(merchant_trans_id)
        except ValueError:
            return ClickError.ERROR_IN_REQUEST, "Invalid merchant_trans_id"

        order = await self.orders.get_by_id(order_id)
        if not order:
            return ClickError.USER_NOT_FOUND, "Order not found"

        tx = await self.orders.get_transaction(PaymentProvider.CLICK, click_trans_id)
        if not tx:
            return ClickError.TRANSACTION_NOT_FOUND, "Transaction not found"

        if error != 0:
            await self.orders.update_transaction_state(
                tx, TransactionState.CANCELLED, cancelled_at=dt.datetime.now(dt.timezone.utc), reason=error
            )
            await self.orders.set_status(order.id, OrderStatus.FAILED)
            return ClickError.SUCCESS, "Success"

        if Decimal(amount) != Decimal(order.amount):
            return ClickError.INVALID_AMOUNT, "Amount mismatch"

        if tx.state == TransactionState.PERFORMED:
            return ClickError.ALREADY_PAID, "Already paid"

        await self.orders.update_transaction_state(
            tx, TransactionState.PERFORMED, performed_at=dt.datetime.now(dt.timezone.utc)
        )
        await self.orders.set_status(order.id, OrderStatus.PAID)
        logger.info("Click payment completed for order #%s", order.id)
        return ClickError.SUCCESS, "Success"

    # ------------------------------------------------------------------
    # Payme Merchant API handlers
    # ------------------------------------------------------------------

    async def payme_check_perform_transaction(self, order_id: int, amount_tiyin: int) -> tuple[bool, int, str]:
        order = await self.orders.get_by_id(order_id)
        if not order:
            return False, PaymeErrorCode.ORDER_NOT_FOUND, "Order not found"
        if order.status in (OrderStatus.CANCELLED, OrderStatus.FAILED):
            return False, PaymeErrorCode.UNABLE_TO_PERFORM, "Order is cancelled"
        expected_tiyin = payme_provider.amount_to_tiyin(Decimal(order.amount))
        if amount_tiyin != expected_tiyin:
            return False, PaymeErrorCode.INVALID_AMOUNT, "Invalid amount"
        return True, 0, ""

    async def payme_create_transaction(
        self,
        provider_tx_id: str,
        order_id: int,
        amount_tiyin: int,
        created_time_ms: int,
    ) -> tuple[PaymentTransaction | None, int, str]:
        existing = await self.orders.get_transaction(PaymentProvider.PAYME, provider_tx_id)
        if existing:
            if existing.state == TransactionState.CANCELLED:
                return None, PaymeErrorCode.UNABLE_TO_PERFORM, "Transaction was cancelled"
            return existing, 0, ""

        ok, code, msg = await self.payme_check_perform_transaction(order_id, amount_tiyin)
        if not ok:
            return None, code, msg

        order = await self.orders.get_by_id(order_id)
        tx = await self.orders.create_transaction(
            order_id=order_id,
            provider=PaymentProvider.PAYME,
            provider_tx_id=provider_tx_id,
            amount=payme_provider.tiyin_to_amount(amount_tiyin),
        )
        await self.orders.set_status(order.id, OrderStatus.PENDING)
        return tx, 0, ""

    async def payme_perform_transaction(self, provider_tx_id: str) -> tuple[PaymentTransaction | None, int, str]:
        tx = await self.orders.get_transaction(PaymentProvider.PAYME, provider_tx_id)
        if not tx:
            return None, PaymeErrorCode.TRANSACTION_NOT_FOUND, "Transaction not found"
        if tx.state == TransactionState.PERFORMED:
            return tx, 0, ""
        if tx.state == TransactionState.CANCELLED:
            return None, PaymeErrorCode.UNABLE_TO_PERFORM, "Transaction already cancelled"

        await self.orders.update_transaction_state(
            tx, TransactionState.PERFORMED, performed_at=dt.datetime.now(dt.timezone.utc)
        )
        await self.orders.set_status(tx.order_id, OrderStatus.PAID)
        logger.info("Payme payment completed for order #%s", tx.order_id)
        return tx, 0, ""

    async def payme_cancel_transaction(
        self, provider_tx_id: str, reason: int
    ) -> tuple[PaymentTransaction | None, int, str]:
        tx = await self.orders.get_transaction(PaymentProvider.PAYME, provider_tx_id)
        if not tx:
            return None, PaymeErrorCode.TRANSACTION_NOT_FOUND, "Transaction not found"

        new_state = (
            TransactionState.CANCELLED_AFTER_PERFORM
            if tx.state == TransactionState.PERFORMED
            else TransactionState.CANCELLED
        )
        await self.orders.update_transaction_state(
            tx, new_state, cancelled_at=dt.datetime.now(dt.timezone.utc), reason=reason
        )
        order = await self.orders.get_by_id(tx.order_id)
        if order and order.status not in (OrderStatus.COMPLETED,):
            await self.orders.set_status(order.id, OrderStatus.CANCELLED)
        return tx, 0, ""

    async def payme_check_transaction(self, provider_tx_id: str) -> tuple[PaymentTransaction | None, int, str]:
        tx = await self.orders.get_transaction(PaymentProvider.PAYME, provider_tx_id)
        if not tx:
            return None, PaymeErrorCode.TRANSACTION_NOT_FOUND, "Transaction not found"
        return tx, 0, ""
