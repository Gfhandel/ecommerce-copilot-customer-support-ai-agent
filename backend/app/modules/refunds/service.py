import math
from typing import List, Optional
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_tasks import send_email
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import ResourceNotFound
from app.modules.orders.enums import OrderStatus
from app.modules.orders.models import Order
from app.modules.refunds.models import Refund, RefundStatus
from app.modules.refunds.repository import RefundRepository
from app.modules.refunds.schemas import RefundDTO, RefundResult
from app.modules.refunds.stripe_simulator import simulate_stripe_refund


class RefundService:
    """Domain service for full-order refunds and manager approval workflow."""

    def __init__(self, repo: RefundRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(record: Refund) -> RefundDTO:
        return RefundDTO(
            id=record.id,
            order_id=record.order_id,
            reason=record.reason,
            status=RefundStatus(record.status),
            approved_by=record.approved_by,
            rejection_reason=record.rejection_reason,
            auto_approved=record.auto_approved,
            stripe_refund_id=record.stripe_refund_id,
            stripe_status=record.stripe_status,
            created_at=record.created_at,
        )

    @staticmethod
    def _is_already_refunded(order: Order) -> bool:
        return order.status == OrderStatus.REFUNDED or any(
            r.status == RefundStatus.PROCESSED for r in (order.refunds or [])
        )

    @staticmethod
    def _has_pending_refund(order: Order) -> bool:
        return any(r.status == RefundStatus.PENDING_APPROVAL for r in (order.refunds or []))

    async def _send_refund_status_email(self, order: Order, refund: Refund, approved: bool) -> None:
        customer_email = await self.repo.get_customer_email(order.customer_id)
        if not customer_email:
            return
        currency_code = order.currency.value if hasattr(order.currency, "value") else str(order.currency)
        if approved:
            subject = f"Refund Processed for Order {order.order_number}"
            html = (
                "<h2>Refund Confirmation</h2>"
                f"<p>Your refund of <strong>{order.total_amount:.2f} {currency_code}</strong> "
                f"for order <strong>{order.order_number}</strong> has been processed successfully.</p>"
                f"<p><strong>Reason:</strong> {refund.reason}</p>"
                f"<p><strong>Reference:</strong> {refund.stripe_refund_id or refund.id}</p>"
            )
        else:
            subject = f"Refund Request Rejected for Order {order.order_number}"
            html = (
                "<h2>Refund Request Update</h2>"
                f"<p>Your refund request of <strong>{order.total_amount:.2f} {currency_code}</strong> "
                f"for order <strong>{order.order_number}</strong> was not approved.</p>"
                f"<p><strong>Reason:</strong> {refund.rejection_reason or 'No reason specified'}</p>"
            )
        send_email.delay([customer_email], subject, html)

    async def list_refunds_for_order(self, order_id: str) -> List[RefundDTO]:
        order = await self.repo.get_order_by_id(order_id)
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")
        refunds = await self.repo.list_by_order_id(order.id)
        return [self.to_dto(r) for r in refunds]

    async def list_pending_refunds(self) -> List[RefundDTO]:
        refunds = await self.repo.list_pending()
        return [self.to_dto(r) for r in refunds]

    async def _finalize_refund(
        self,
        order: Order,
        refund: Refund,
        approved_by: Optional[str],
        auto_approved: bool,
        message_prefix: str,
    ) -> RefundResult:
        if (
            not isinstance(order.total_amount, (int, float))
            or not math.isfinite(order.total_amount)
            or order.total_amount <= 0
            or self._is_already_refunded(order)
        ):
            return RefundResult(
                success=False,
                refund_id=refund.id,
                order_id=order.id,
                amount=order.total_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus(refund.status),
                message="Order has already been refunded or has a zero total.",
                auto_approved=auto_approved,
                approved_by=approved_by,
            )

        currency_code = order.currency.value if hasattr(order.currency, "value") else str(order.currency)
        stripe_res = simulate_stripe_refund(
            order_id=order.id,
            amount=order.total_amount,
            currency=currency_code,
            reason=refund.reason,
        )

        refund.status = RefundStatus.PROCESSED
        refund.approved_by = approved_by
        refund.auto_approved = auto_approved
        refund.stripe_refund_id = stripe_res.id
        refund.stripe_status = stripe_res.status
        order.status = OrderStatus.REFUNDED

        refund = await self.repo.add_refund_and_update_order(refund, order)
        await self._send_refund_status_email(order, refund, approved=True)

        return RefundResult(
            success=True,
            refund_id=refund.id,
            order_id=order.id,
            amount=order.total_amount,
            new_status=OrderStatus(order.status),
            refund_status=RefundStatus.PROCESSED,
            message=f"{message_prefix} for order {order.order_number} (Stripe {stripe_res.id}).",
            auto_approved=auto_approved,
            approved_by=approved_by,
            stripe_refund_id=stripe_res.id,
            stripe_status=stripe_res.status,
        )

    async def _get_refund(self, refund_id: str) -> Refund:
        refund = await self.repo.get_by_id(refund_id)
        if not refund:
            raise ResourceNotFound(f"Refund '{refund_id}' not found.")
        return refund

    @staticmethod
    def _already_resolved_result(refund: Refund) -> RefundResult:
        return RefundResult(
            success=False,
            refund_id=refund.id,
            order_id=refund.order.id,
            amount=refund.order.total_amount,
            new_status=OrderStatus(refund.order.status),
            refund_status=RefundStatus(refund.status),
            message=f"Refund '{refund.id}' is already {refund.status.value}.",
            auto_approved=refund.auto_approved,
            approved_by=refund.approved_by,
            stripe_refund_id=refund.stripe_refund_id,
            stripe_status=refund.stripe_status,
        )

    async def execute_refund(
        self,
        order_id: str,
        reason: str,
        approved_by: Optional[str] = None,
        auto_approved: Optional[bool] = None,
    ) -> RefundResult:
        order = await self.repo.get_order_by_id(order_id)
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")

        refund_amount = order.total_amount
        if isinstance(refund_amount, bool) or not isinstance(refund_amount, (int, float)) or not math.isfinite(refund_amount) or refund_amount <= 0:
            raise ValueError(f"Invalid order total amount for refund: {refund_amount!r}.")

        if self._is_already_refunded(order):
            return RefundResult(
                success=False,
                order_id=order.id,
                amount=refund_amount,
                new_status=OrderStatus(order.status),
                message="Order has already been refunded.",
                auto_approved=bool(auto_approved),
                approved_by=approved_by,
            )

        if self._has_pending_refund(order) and approved_by is None:
            return RefundResult(
                success=False,
                order_id=order.id,
                amount=refund_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus.PENDING_APPROVAL,
                message="A refund request is already pending manager approval for this order.",
                auto_approved=False,
                approved_by=None,
            )

        exceeds_limit = refund_amount > settings.AUTO_APPROVE_REFUND_LIMIT
        if exceeds_limit and approved_by is None:
            pending_record = Refund(
                order_id=order.id,
                reason=reason,
                status=RefundStatus.PENDING_APPROVAL,
                approved_by=None,
                auto_approved=False,
            )
            pending_record = await self.repo.save_refund(pending_record)
            return RefundResult(
                success=True,
                refund_id=pending_record.id,
                order_id=order.id,
                amount=refund_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus.PENDING_APPROVAL,
                message=(
                    f"Refund request of ${refund_amount:.2f} for order {order.order_number} exceeds the "
                    f"auto-approval limit and is pending manager approval."
                ),
                auto_approved=False,
                approved_by=None,
            )

        is_auto = (not exceeds_limit) if auto_approved is None else auto_approved
        refund_record = Refund(
            order_id=order.id,
            reason=reason,
        )
        return await self._finalize_refund(
            order=order,
            refund=refund_record,
            approved_by=approved_by,
            auto_approved=is_auto,
            message_prefix=f"Refund of ${refund_amount:.2f} processed successfully",
        )

    async def approve_refund(self, refund_id: str, manager_id: str) -> RefundResult:
        refund = await self._get_refund(refund_id)
        if refund.status != RefundStatus.PENDING_APPROVAL:
            return self._already_resolved_result(refund)
        return await self._finalize_refund(
            order=refund.order,
            refund=refund,
            approved_by=manager_id,
            auto_approved=False,
            message_prefix=f"Refund of ${refund.order.total_amount:.2f} approved by manager and processed",
        )

    async def reject_refund(
        self,
        refund_id: str,
        manager_id: str,
        denial_reason: str,
    ) -> RefundResult:
        refund = await self._get_refund(refund_id)
        if refund.status != RefundStatus.PENDING_APPROVAL:
            return self._already_resolved_result(refund)

        order = refund.order
        refund.status = RefundStatus.REJECTED
        refund.approved_by = manager_id
        refund.rejection_reason = denial_reason.strip()
        refund = await self.repo.save_refund(refund)
        await self._send_refund_status_email(order, refund, approved=False)

        return RefundResult(
            success=True,
            refund_id=refund.id,
            order_id=order.id,
            amount=order.total_amount,
            new_status=OrderStatus(order.status),
            refund_status=RefundStatus.REJECTED,
            message=f"Refund '{refund_id}' rejected by manager: {refund.rejection_reason}",
            auto_approved=False,
            approved_by=manager_id,
        )


def get_refund_service(session: AsyncSession = Depends(get_db)) -> RefundService:
    """FastAPI dependency wiring AsyncSession -> RefundRepository -> RefundService."""
    return RefundService(RefundRepository(session))
