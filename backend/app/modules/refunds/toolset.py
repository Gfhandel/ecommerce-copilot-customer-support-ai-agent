import re
from pydantic_ai import RunContext
from pydantic_ai.exceptions import ApprovalRequired, ModelRetry, ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.config import settings
from app.core.database import get_session
from app.core.deps import ERPDeps, UserRole
from app.core.exceptions import RBACPermissionDenied
from app.modules.copilot.enums import ActionType
from app.modules.orders.enums import OrderStatus
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService
from app.modules.refunds.repository import RefundRepository
from app.modules.refunds.service import RefundService

refunds_toolset = FunctionToolset[ERPDeps]()


@refunds_toolset.tool
async def issue_refund(
    ctx: RunContext[ERPDeps],
    order_id: str,
    reason: str,
) -> dict:
    """Issue a refund against a purchased customer order.

    The refundable amount is derived from the order's remaining balance.
    Refunds up to the configured limit are auto-approved.
    Refunds exceeding the threshold are saved as PENDING_APPROVAL and require manager approval.

    Args:
        ctx: Execution context containing caller role and tenant_id.
        order_id: The order identifier format 'ORD-XXXX'.
        reason: Explanation/justification for the refund request.
    """
    try:
        ctx.deps.assert_active_verified_account("issue refunds")
    except RBACPermissionDenied as exc:
        raise ToolFailed(str(exc)) from exc

    cleaned_id = order_id.strip()
    upper_id = cleaned_id.upper()
    is_order_num = bool(re.match(r"^ORD-\d{4,}$", upper_id))
    is_uuid = bool(re.match(r"^[0-9a-fA-F-]{36}$", cleaned_id))
    if not is_order_num and not is_uuid:
        raise ModelRetry(
            f"Invalid order ID format '{order_id}'. Provide an order number (e.g. 'ORD-1042') or order UUID."
        )
    lookup_key = upper_id if is_order_num else cleaned_id

    async with get_session() as session:
        order_svc = OrderService(OrderRepository(session))
        try:
            order = await order_svc.get_order_by_id(order_id=lookup_key)
        except Exception as e:
            raise ToolFailed(f"Cannot refund order '{lookup_key}': {str(e)}")

        if not ctx.deps.is_manager and order.customer_id != ctx.deps.user_id:
            raise ToolFailed(f"Access denied: Order '{lookup_key}' belongs to another customer.")

        if order.status == OrderStatus.REFUNDED or order.total_amount <= 0:
            raise ToolFailed(f"Order '{order.order_number}' has already been refunded or has no refundable balance.")

        refundable_amount = order.total_amount
        refund_svc = RefundService(RefundRepository(session))
        threshold = settings.AUTO_APPROVE_REFUND_LIMIT

        if refundable_amount > threshold:
            is_pre_approved = getattr(ctx, "tool_call_approved", False)
            if not is_pre_approved and not ctx.deps.is_manager:
                pending = await refund_svc.execute_refund(
                    order_id=order.id,
                    reason=reason,
                    approved_by=None,
                )
                raise ApprovalRequired(
                    metadata={
                        "action": ActionType.ISSUE_REFUND.value,
                        "refund_id": pending.refund_id,
                        "order_id": order.id,
                        "order_number": order.order_number,
                        "amount": refundable_amount,
                        "reason": reason,
                        "required_role": UserRole.MANAGER.value,
                        "customer_id": order.customer_id,
                        "order_total": order.total_amount,
                    }
                )

        result = await refund_svc.execute_refund(
            order_id=order.id,
            reason=reason,
            approved_by=ctx.deps.user_id if ctx.deps.is_manager else None,
            auto_approved=(refundable_amount <= threshold),
        )
        return result.model_dump()
