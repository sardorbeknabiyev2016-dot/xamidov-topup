from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.notifier import notify_admin_new_paid_order, notify_user_payment_received
from app.domain.enums import OrderStatus
from app.logger import get_logger
from app.payments.click import ClickAction, ClickError, click_provider
from app.services.order_service import OrderService

router = APIRouter(prefix="/webhooks/click", tags=["click"])
logger = get_logger(__name__)


@router.post("/")
async def click_webhook(
    click_trans_id: str = Form(...),
    service_id: str = Form(...),
    click_paydoc_id: str = Form(""),
    merchant_trans_id: str = Form(...),
    amount: str = Form(...),
    action: str = Form(...),
    error: str = Form("0"),
    error_note: str = Form(""),
    sign_time: str = Form(...),
    sign_string: str = Form(...),
    merchant_prepare_id: str = Form(""),
    session: AsyncSession = Depends(db_session),
) -> dict:
    valid = click_provider.verify_signature(
        click_trans_id=click_trans_id,
        service_id=service_id,
        merchant_trans_id=merchant_trans_id,
        amount=amount,
        action=action,
        sign_time=sign_time,
        sign_string=sign_string,
        merchant_prepare_id=merchant_prepare_id or None,
    )
    if not valid:
        logger.warning("Click webhook: invalid signature for trans_id=%s", click_trans_id)
        return {
            "click_trans_id": click_trans_id,
            "merchant_trans_id": merchant_trans_id,
            "error": ClickError.SIGN_CHECK_FAILED,
            "error_note": "SIGN CHECK FAILED!",
        }

    order_service = OrderService(session)
    action_int = int(action)

    if action_int == ClickAction.PREPARE:
        code, note, merchant_prepare_id_out = await order_service.click_prepare(
            click_trans_id=click_trans_id,
            merchant_trans_id=merchant_trans_id,
            amount=Decimal(amount),
        )
        return {
            "click_trans_id": click_trans_id,
            "merchant_trans_id": merchant_trans_id,
            "merchant_prepare_id": merchant_prepare_id_out,
            "error": code,
            "error_note": note,
        }

    if action_int == ClickAction.COMPLETE:
        code, note = await order_service.click_complete(
            click_trans_id=click_trans_id,
            merchant_trans_id=merchant_trans_id,
            amount=Decimal(amount),
            error=int(error),
        )

        if code == ClickError.SUCCESS and int(error) == 0:
            order = await order_service.get_order(int(merchant_trans_id))
            if order and order.status == OrderStatus.PAID:
                await notify_user_payment_received(order)
                notified = await notify_admin_new_paid_order(order)
                if notified:
                    chat_id, message_id = notified
                    await order_service.mark_admin_notified(order.id, chat_id, message_id)

        return {
            "click_trans_id": click_trans_id,
            "merchant_trans_id": merchant_trans_id,
            "merchant_confirm_id": merchant_trans_id,
            "error": code,
            "error_note": note,
        }

    return {
        "click_trans_id": click_trans_id,
        "merchant_trans_id": merchant_trans_id,
        "error": ClickError.ACTION_NOT_FOUND,
        "error_note": "Action not found",
    }
