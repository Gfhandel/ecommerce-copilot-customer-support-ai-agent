import math
from typing import Any, Dict, List, Optional, Sequence, Union
from pydantic_ai import Agent, DeferredToolRequests, UsageLimits
from pydantic_ai.messages import ModelMessage, ToolCallPart, ToolReturnPart

from app.core.config import settings
from app.core.database import get_session
from app.core.deps import ERPDeps
from app.modules.copilot.schemas import (
    ApprovalDecision,
    FormSubmission,
    HITLStatus,
    HITLType,
    ToolExecutionStatus,
    ToolName,
)
from app.modules.knowledge_base.toolset import kb_toolset
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService
from app.modules.orders.toolset import orders_toolset
from app.modules.products.toolset import products_toolset
from app.modules.refunds.repository import RefundRepository
from app.modules.refunds.service import RefundService
from app.modules.refunds.toolset import refunds_toolset
from app.modules.support.toolset import support_toolset

SYSTEM_PROMPT = """You are the E-Commerce Customer Support AI Copilot.
You assist customers and support managers with orders, shipping tracking, refunds/returns, store policies, and support tickets.

Guidelines:
- Grounded Answers: Always query the knowledge base (`search_knowledge_base`) for questions about return windows, shipping timelines, warranties, or store policy. Never hallucinate policies.
- Orders & Refunds: Use `lookup_order` (e.g. ORD-1042) to inspect purchased items, order total, shipping tracking, and delivery estimates.
   - For refunds up to AUTO_APPROVE_REFUND_LIMIT, use `issue_refund` on the order which auto-approves.
   - For refunds exceeding AUTO_APPROVE_REFUND_LIMIT, call `issue_refund` knowing it triggers a manager approval gate (`ApprovalRequired`).
   - If detailed item condition or photos are needed before deciding, call `request_refund_details_form`.
- Human Escalation: If a customer requests a human or manager, or an issue cannot be resolved, call `request_human_escalation`.
- Support Tickets: Call `create_support_ticket` for product issues or tracking open inquiries.
- Tone: Be polite, concise, professional, and helpful. Format your responses with clear markdown.
"""


def create_agent() -> Agent[ERPDeps, Union[str, DeferredToolRequests]]:
    """Build the Pydantic AI agent with all e-commerce domain toolsets attached."""
    # Fail fast at startup if no LLM API key is configured
    if settings.has_gemini:
        model = settings.PRIMARY_MODEL
    elif settings.has_groq:
        model = settings.FALLBACK_MODEL
    else:
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY or GROQ_API_KEY in the environment."
        )

    # Allow both normal text replies (str) and paused HITL gates (DeferredToolRequests)
    return Agent(
        model,
        deps_type=ERPDeps,
        output_type=[str, DeferredToolRequests],
        system_prompt=SYSTEM_PROMPT,
        toolsets=[
            products_toolset,
            orders_toolset,
            refunds_toolset,
            kb_toolset,
            support_toolset,
        ],
    )


erp_copilot_agent = create_agent()


def _validate_positive_amount(raw_amount: Any, field_name: str = "amount") -> float:
    """Ensure a monetary amount is a finite number greater than zero."""
    if isinstance(raw_amount, bool):
        raise ValueError(f"Invalid '{field_name}': boolean values are not valid amounts.")
    try:
        amount = float(raw_amount)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid '{field_name}': '{raw_amount}' is not a valid number.") from exc

    if not math.isfinite(amount) or amount <= 0:
        raise ValueError(f"Invalid '{field_name}': {amount} must be greater than zero.")
    return amount


def _extract_tool_calls(messages: Sequence[ModelMessage]) -> List[Dict[str, Any]]:
    """Build UI tool-badge records by pairing each tool call with its return output."""
    calls_by_id: Dict[str, Dict[str, Any]] = {}
    tool_calls: List[Dict[str, Any]] = []

    for msg in messages:
        for part in msg.parts:
            if isinstance(part, ToolCallPart):
                badge = {
                    "tool_name": part.tool_name,
                    "args": part.args_as_dict(),
                    "output": None,
                    "status": ToolExecutionStatus.COMPLETED.value,
                }
                if part.tool_call_id:
                    calls_by_id[part.tool_call_id] = badge
                tool_calls.append(badge)
            elif isinstance(part, ToolReturnPart) and part.tool_call_id in calls_by_id:
                calls_by_id[part.tool_call_id]["output"] = part.content

    return tool_calls


def _build_hitl_pause(
    deferred: DeferredToolRequests,
    tool_calls: List[Dict[str, Any]],
) -> tuple[Dict[str, Any], str]:
    """Convert a paused Pydantic AI gate into an HITL payload and message for the UI."""
    if deferred.approvals:
        call = deferred.approvals[0]
        hitl_type = HITLType.APPROVAL_REQUIRED.value
        tool_status = ToolExecutionStatus.APPROVAL_REQUIRED.value
    elif deferred.calls:
        call = deferred.calls[0]
        hitl_type = HITLType.CALL_DEFERRED.value
        tool_status = ToolExecutionStatus.CALL_DEFERRED.value
    else:
        raise ValueError("DeferredToolRequests contained neither approvals nor deferred calls.")

    for tc in tool_calls:
        if tc["tool_name"] == call.tool_name:
            tc["status"] = tool_status

    metadata = dict(deferred.metadata.get(call.tool_call_id, {}))
    hitl_action = {
        "type": hitl_type,
        "metadata": metadata,
        "status": HITLStatus.PENDING.value,
    }

    order_id = metadata.get("order_id", "")
    if hitl_type == HITLType.APPROVAL_REQUIRED.value:
        amount = metadata.get("amount")
        amount_str = f"${float(amount):.2f}" if isinstance(amount, (int, float)) else "the requested amount"
        message = (
            f"### Refund Request Pending Approval\n\n"
            f"The requested refund of **{amount_str}** for order **{order_id}** exceeds the "
            f"**${settings.AUTO_APPROVE_REFUND_LIMIT:.2f} auto-approval threshold**. "
            f"It has been submitted for **Manager Review**."
        )
    else:
        message = (
            f"To process your return request for **{order_id}**, "
            f"please fill out the interactive return details form below."
        )

    return hitl_action, message


async def _handle_pre_approved_refund(
    decision: ApprovalDecision,
    deps: ERPDeps,
) -> Dict[str, Any]:
    """Execute an order refund after a manager approves it via POST /copilot/resume."""
    override_args = decision.override_args or {}

    order_id = decision.order_id or override_args.get("order_id")
    if not order_id:
        raise ValueError("Missing required 'order_id' in approval decision.")

    raw_amount = override_args.get("amount")
    if raw_amount is None:
        raise ValueError("Missing required 'amount' in approval decision.")
    amount = _validate_positive_amount(raw_amount, field_name="amount")

    reason = decision.reason or override_args.get("reason")
    if not reason:
        raise ValueError("Missing required 'reason' in approval decision.")

    async with get_session() as session:
        svc = RefundService(RefundRepository(session))
        refund = await svc.execute_refund(
            order_id=order_id,
            amount=amount,
            reason=reason,
            approved_by=deps.user_id,
            auto_approved=False,
        )

    stripe_info = (
        f"\n- **Stripe Refund ID**: `{refund.stripe_refund_id}` ({refund.stripe_status})"
        if refund.stripe_refund_id
        else ""
    )
    return {
        "content": (
            f"### Refund Approved and Processed\n\n"
            f"A refund of **${amount:.2f}** has been processed for order **{order_id}**.\n\n"
            f"- **New Status**: `{refund.new_status.value}`\n"
            f"- **Approval**: Approved by Manager `{deps.user_id}`{stripe_info}"
        ),
        "tool_calls": [
            {
                "tool_name": ToolName.ISSUE_REFUND.value,
                "args": {"order_id": order_id, "amount": amount, "reason": reason},
                "output": refund.model_dump(),
                "status": ToolExecutionStatus.COMPLETED.value,
            }
        ],
        "hitl_action": None,
    }


async def _handle_deferred_form(
    form_data: FormSubmission,
    deps: ERPDeps,
) -> Dict[str, Any]:
    """Confirm and record a customer's return form submitted via POST /copilot/resume."""
    if not form_data.data:
        raise ValueError("Submitted form_data.data cannot be empty.")

    async with get_session() as session:
        svc = OrderService(OrderRepository(session))
        order = await svc.get_order_by_id(order_id=form_data.order_id)

    submitted_lines = "\n".join(f"- **{k}**: {v}" for k, v in form_data.data.items())

    return {
        "content": (
            f"### Return Details Received for **{order.id}**\n\n"
            f"Thank you for submitting the required details:\n\n"
            f"{submitted_lines}\n\n"
            f"Your return claim for order **{order.id}** (${order.total_amount:.2f} {order.currency.value}) is now queued for review."
        ),
        "tool_calls": [
            {
                "tool_name": ToolName.REQUEST_REFUND_DETAILS_FORM.value,
                "args": {
                    "widget": form_data.widget.value,
                    "order_id": order.id,
                    "data": form_data.data,
                },
                "output": {"submitted": True, "order_id": order.id},
                "status": ToolExecutionStatus.COMPLETED.value,
            }
        ],
        "hitl_action": None,
    }


async def execute_agent_turn(
    prompt: str,
    deps: ERPDeps,
    pre_approved_action: Optional[ApprovalDecision] = None,
    form_data: Optional[FormSubmission] = None,
) -> Dict[str, Any]:
    """Run one copilot turn: either resume a paused HITL step or ask the AI agent."""
    if pre_approved_action is not None:
        return await _handle_pre_approved_refund(pre_approved_action, deps)
    if form_data is not None:
        return await _handle_deferred_form(form_data, deps)

    result = await erp_copilot_agent.run(
        prompt,
        deps=deps,
        usage_limits=UsageLimits(request_limit=10),
    )
    tool_calls = _extract_tool_calls(result.new_messages())

    if isinstance(result.output, DeferredToolRequests):
        hitl_action, content = _build_hitl_pause(result.output, tool_calls)
        return {
            "content": content,
            "tool_calls": tool_calls,
            "hitl_action": hitl_action,
        }

    return {
        "content": str(result.output),
        "tool_calls": tool_calls,
        "hitl_action": None,
    }
