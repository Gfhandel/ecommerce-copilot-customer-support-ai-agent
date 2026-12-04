import re
from typing import Optional
from pydantic_ai import RunContext
from pydantic_ai.exceptions import ModelRetry, ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.database import get_session
from app.core.deps import ERPDeps
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService


orders_toolset = FunctionToolset[ERPDeps]()


@orders_toolset.tool
async def lookup_order(ctx: RunContext[ERPDeps], order_id: str) -> dict:
    """Look up an existing customer order, purchased items, and shipping tracking details.

    Args:
        ctx: Execution context containing tenant_id.
        order_id: Order identifier formatted strictly as 'ORD-XXXX' (e.g. ORD-1042).
    """
    cleaned_id = order_id.strip().upper()
    if not re.match(r"^ORD-\d{4}$", cleaned_id):
        raise ModelRetry(
            f"Invalid order format '{order_id}'. Order IDs must follow the format 'ORD-XXXX' (e.g. ORD-1042)."
        )

    try:
        async with get_session() as session:
            svc = OrderService(OrderRepository(session))
            dto = await svc.get_order_by_id(order_id=cleaned_id)
            if not ctx.deps.is_manager and dto.customer_id != ctx.deps.user_id:
                raise ToolFailed(f"Access denied: Order '{cleaned_id}' belongs to another customer.")
            tracking = await svc.get_order_tracking(order_id=cleaned_id)
            return {
                **dto.model_dump(),
                "tracking_url": tracking.tracking_url,
            }
    except Exception as e:
        raise ToolFailed(f"Could not retrieve order '{cleaned_id}': {str(e)}")


@orders_toolset.tool
async def lookup_customer_orders(
    ctx: RunContext[ERPDeps],
    customer_id: Optional[str] = None,
) -> list:
    """List recent orders associated with the current customer or a specified customer.

    Args:
        ctx: Execution context with tenant_id and caller user_id.
        customer_id: Optional customer identifier. If omitted, uses current authenticated user.
    """
    target_customer = ctx.deps.resolve_customer_scope(customer_id)
    async with get_session() as session:
        svc = OrderService(OrderRepository(session))
        orders = await svc.list_orders_for_customer(customer_id=target_customer)
        return [o.model_dump() for o in orders]
