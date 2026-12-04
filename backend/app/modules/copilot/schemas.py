from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.modules.threads.models import (
    HITLStatus,
    HITLType,
    MessageRole,
    ToolExecutionStatus,
)


class SSEEventType(str, Enum):
    THREAD_INIT = "thread_init"
    TOOL_CALL = "tool_call"
    HITL_REQUIRED = "hitl_required"
    TEXT_DELTA = "text_delta"
    DONE = "done"
    ERROR = "error"


class ActionType(str, Enum):
    ISSUE_REFUND = "issue_refund"


class ToolName(str, Enum):
    LOOKUP_ORDER = "lookup_order"
    ISSUE_REFUND = "issue_refund"
    REQUEST_REFUND_DETAILS_FORM = "request_refund_details_form"
    REQUEST_HUMAN_ESCALATION = "request_human_escalation"
    CREATE_SUPPORT_TICKET = "create_support_ticket"
    SEARCH_KNOWLEDGE_BASE = "search_knowledge_base"


class DeferredWidget(str, Enum):
    REFUND_DETAILS_FORM = "refund_details_form"


class ApprovalActor(str, Enum):
    COPILOT_AGENT = "copilot-agent"


class TicketCategory(str, Enum):
    TECHNICAL_SUPPORT = "Technical Support"
    GENERAL_SUPPORT = "General Support"
    BILLING = "Billing"


REFUND_DETAILS_FORM_FIELDS: tuple[str, ...] = (
    "item_condition",
    "damage_reason",
    "damage_photo_attached",
)


class ChatRequest(BaseModel):
    thread_id: Optional[str] = Field(None, description="Optional conversation thread ID; generated if omitted")
    message: str = Field(..., min_length=1, description="User prompt message")


class ApprovalDecision(BaseModel):
    action: ActionType = Field(default=ActionType.ISSUE_REFUND, description="Action being approved or denied")
    approved: bool = Field(..., description="True if approved, False if denied")
    order_id: Optional[str] = Field(None, description="Target order ID")
    reason: Optional[str] = Field(None, description="Approval reason")
    override_args: Optional[Dict[str, Any]] = Field(None, description="Optional override arguments (e.g. edited refund amount)")
    denial_reason: Optional[str] = Field(None, description="Reason if denied")


class FormSubmission(BaseModel):
    widget: DeferredWidget = Field(..., description="Target widget (e.g. refund_details_form)")
    order_id: str = Field(...)
    data: Dict[str, Any] = Field(default_factory=dict, description="Customer form input key-values")


class ResumeRequest(BaseModel):
    thread_id: str = Field(..., description="Target thread to resume")
    approval: Optional[ApprovalDecision] = Field(None, description="HITL approval decision if responding to ApprovalRequired")
    form_submission: Optional[FormSubmission] = Field(None, description="Structured form response if responding to CallDeferred")


class ChatResponseDTO(BaseModel):
    thread_id: str
    message_id: str
    role: MessageRole = MessageRole.ASSISTANT
    content: str
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    hitl_action: Optional[Dict[str, Any]] = None
