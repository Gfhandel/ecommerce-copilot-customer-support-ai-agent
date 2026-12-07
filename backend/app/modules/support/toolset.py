from typing import List, Optional
from pydantic_ai import RunContext
from pydantic_ai.exceptions import CallDeferred, ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.database import get_session
from app.core.deps import ERPDeps
from app.modules.copilot.enums import DeferredWidget
from app.modules.support.enums import TicketCategory, TicketUrgency
from app.modules.support.repository import SupportTicketRepository
from app.modules.support.service import SupportService


support_toolset = FunctionToolset[ERPDeps]()


@support_toolset.tool
async def create_support_ticket(
    ctx: RunContext[ERPDeps],
    subject: str,
    description: str,
    category: TicketCategory,
    urgency: TicketUrgency,
) -> dict:
    """Create a tracked customer support ticket for unresolved inquiries or product issues.

    Select the most appropriate `category` and `urgency` based on the customer's reported issue.

    Args:
        ctx: Execution context containing tenant_id and caller user_id.
        subject: Brief title describing the issue.
        description: Detailed explanation of the customer inquiry or problem.
        category: TicketCategory enum selected from the issue context.
        urgency: TicketUrgency enum ('LOW', 'MEDIUM', 'HIGH', or 'CRITICAL') based on severity.
    """
    async with get_session() as session:
        svc = SupportService(SupportTicketRepository(session))
        ticket = await svc.create_ticket(
            customer_id=ctx.deps.user_id,
            subject=subject,
            category=category,
            description=description,
            urgency=urgency,
        )
        return ticket.model_dump()


@support_toolset.tool
async def request_human_escalation(
    ctx: RunContext[ERPDeps],
    reason: str,
    urgency: TicketUrgency = TicketUrgency.HIGH,
    ticket_id: Optional[str] = None,
) -> dict:
    """Escalate the current interaction or an existing support ticket to a human support specialist.

    Use this when the customer asks to speak with a human or manager, or when an issue
    cannot be resolved with automated policies.

    Args:
        ctx: Execution context containing caller user_id and role.
        reason: Explanation of why human handover is required.
        urgency: TicketUrgency enum ('MEDIUM', 'HIGH', or 'CRITICAL').
        ticket_id: Optional existing ticket UUID or ticket number (e.g. 'TK-101') to escalate.
    """
    try:
        async with get_session() as session:
            svc = SupportService(SupportTicketRepository(session))
            res = await svc.escalate_to_human(
                customer_id=ctx.deps.user_id,
                reason=reason,
                urgency=urgency,
                ticket_id=ticket_id,
            )
            return res.model_dump()
    except Exception as exc:
        raise ToolFailed(f"Could not escalate ticket: {str(exc)}")


@support_toolset.tool
async def request_refund_details_form(
    ctx: RunContext[ERPDeps],
    order_id: str,
    fields: Optional[List[str]] = None,
) -> dict:
    """Request detailed return/refund information by presenting an interactive form to the user.

    This invokes a CallDeferred action so the frontend dynamically renders a structured form widget.

    Args:
        ctx: Execution context containing tenant_id.
        order_id: The target order ID (e.g. ORD-2089).
        fields: Required fields to collect from the customer (e.g. ['item_condition', 'refund_reason', 'damage_photos_attached']).
    """
    requested_fields = fields or ["item_condition", "refund_reason", "damage_photos_attached"]

    raise CallDeferred(
        metadata={
            "widget": DeferredWidget.REFUND_DETAILS_FORM.value,
            "order_id": order_id,
            "fields": requested_fields,
            "instructions": f"Please fill in the required return details for {order_id} to continue.",
        }
    )
