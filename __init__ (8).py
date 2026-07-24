from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.notifier import notify_admin_new_paid_order, notify_user_payment_received
from app.domain.enums import OrderStatus
from app.infrastructure.repositories.order_repo import OrderRepository
from app.logger import get_logger
from app.payments.payme import PaymeErrorCode, payme_provider
from app.services.order_service import OrderService

router = APIRouter(prefix="/webhooks/payme", tags=["payme"])
logger = get_logger(__name__)


def _rpc_error(request_id, code: int, message: str) -> JSONResponse:
    return JSONResponse(
        {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": code, "message": {"ru": message, "uz": message, "en": message}},
        }
    )


def _rpc_result(request_id, result: dict) -> JSONResponse:
    return JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": result})


def _tx_state_code(state) -> int:
    from app.domain.enums import TransactionState

    mapping = {
        TransactionState.CREATED: 1,
        TransactionState.PERFORMED: 2,
        TransactionState.CANCELLED: -1,
        TransactionState.CANCELLED_AFTER_PERFORM: -2,
    }
    return mapping.get(state, 1)


@router.post("/")
async def payme_webhook(request: Request, session: AsyncSession = Depends(db_session)) -> JSONResponse:
    body = await request.json()
    request_id = body.get("id")
    method = body.get("method")
    params = body.get("params") or {}

    if not payme_provider.verify_auth_header(request.headers.get("Authorization")):
        return _rpc_error(request_id, PaymeErrorCode.WRONG_AUTH, "Authorization failed")

    order_service = OrderService(session)

    try:
        if method == "CheckPerformTransaction":
            order_id = int(params["account"]["order_id"])
            amount_tiyin = int(params["amount"])
            ok, code, msg = await order_service.payme_check_perform_transaction(order_id, amount_tiyin)
            if not ok:
                return _rpc_error(request_id, code, msg)
            return _rpc_result(request_id, {"allow": True})

        if method == "CreateTransaction":
            provider_tx_id = params["id"]
            order_id = int(params["account"]["order_id"])
            amount_tiyin = int(params["amount"])
            created_time_ms = int(params["time"])

            tx, code, msg = await order_service.payme_create_transaction(
                provider_tx_id, order_id, amount_tiyin, created_time_ms
            )
            if tx is None:
                return _rpc_error(request_id, code, msg)
            return _rpc_result(
                request_id,
                {
                    "create_time": created_time_ms,
                    "transaction": str(tx.id),
                    "state": _tx_state_code(tx.state),
                },
            )

        if method == "PerformTransaction":
            provider_tx_id = params["id"]
            tx, code, msg = await order_service.payme_perform_transaction(provider_tx_id)
            if tx is None:
                return _rpc_error(request_id, code, msg)

            order = await order_service.get_order(tx.order_id)
            if order and order.status == OrderStatus.PAID:
                await notify_user_payment_received(order)
                notified = await notify_admin_new_paid_order(order)
                if notified:
                    chat_id, message_id = notified
                    await order_service.mark_admin_notified(order.id, chat_id, message_id)

            perform_time_ms = int(tx.performed_at.timestamp() * 1000) if tx.performed_at else 0
            return _rpc_result(
                request_id,
                {
                    "transaction": str(tx.id),
                    "perform_time": perform_time_ms,
                    "state": _tx_state_code(tx.state),
                },
            )

        if method == "CancelTransaction":
            provider_tx_id = params["id"]
            reason = int(params.get("reason", 0))
            tx, code, msg = await order_service.payme_cancel_transaction(provider_tx_id, reason)
            if tx is None:
                return _rpc_error(request_id, code, msg)
            cancel_time_ms = int(tx.cancelled_at.timestamp() * 1000) if tx.cancelled_at else 0
            return _rpc_result(
                request_id,
                {
                    "transaction": str(tx.id),
                    "cancel_time": cancel_time_ms,
                    "state": _tx_state_code(tx.state),
                },
            )

        if method == "CheckTransaction":
            provider_tx_id = params["id"]
            tx, code, msg = await order_service.payme_check_transaction(provider_tx_id)
            if tx is None:
                return _rpc_error(request_id, code, msg)
            perform_time_ms = int(tx.performed_at.timestamp() * 1000) if tx.performed_at else 0
            cancel_time_ms = int(tx.cancelled_at.timestamp() * 1000) if tx.cancelled_at else 0
            create_time_ms = int(tx.created_at.timestamp() * 1000) if tx.created_at else 0
            return _rpc_result(
                request_id,
                {
                    "create_time": create_time_ms,
                    "perform_time": perform_time_ms,
                    "cancel_time": cancel_time_ms,
                    "transaction": str(tx.id),
                    "state": _tx_state_code(tx.state),
                    "reason": tx.reason,
                },
            )

        if method == "GetStatement":
            orders_repo = OrderRepository(session)
            return _rpc_result(request_id, {"transactions": []})

        return _rpc_error(request_id, PaymeErrorCode.METHOD_NOT_FOUND, "Method not found")

    except (KeyError, ValueError, TypeError) as exc:
        logger.warning("Payme webhook bad request: %s", exc)
        return _rpc_error(request_id, PaymeErrorCode.INVALID_REQUEST, "Invalid request")
