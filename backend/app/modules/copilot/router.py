import json
from uuid6 import uuid7
from typing import Any, AsyncGenerator, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.deps import ERPDeps, get_erp_deps
from app.modules.copilot import agent
from app.modules.copilot.guardrails import (
    filter_output_guardrails,
    validate_input_guardrails,
)
from app.modules.copilot.enums import SSEEventType
from app.modules.copilot.schemas import (
    ChatRequest,
    ChatResponseDTO,
    ResumeRequest,
)
from app.modules.threads.enums import HITLStatus, MessageRole, ToolExecutionStatus
from app.modules.threads.schemas import HITLActionDTO, ToolExecutionBadgeDTO
from app.modules.threads.service import ThreadService, get_thread_service

router = APIRouter(prefix="/copilot", tags=["Copilot"], dependencies=[Depends(get_erp_deps)])


def _resolve_thread_id(thread_id: Optional[str]) -> str:
    """Use the provided thread_id or generate a new UUID for a fresh conversation."""
    if thread_id and thread_id.strip():
        return thread_id.strip()
    return str(uuid7())


def _build_tool_badges(raw_tool_calls: List[Dict[str, Any]]) -> List[ToolExecutionBadgeDTO]:
    """Convert raw agent tool call dicts into typed ToolExecutionBadgeDTO objects."""
    return [
        ToolExecutionBadgeDTO(
            tool_name=tc["tool_name"],
            args=tc.get("args", {}),
            output=tc.get("output"),
            status=tc.get("status", ToolExecutionStatus.COMPLETED.value),
        )
        for tc in raw_tool_calls
    ]


def _build_hitl_dto(raw_hitl: Optional[Dict[str, Any]]) -> Optional[HITLActionDTO]:
    """Convert a raw HITL pause dict into a typed HITLActionDTO if present."""
    if not raw_hitl:
        return None
    return HITLActionDTO(
        type=raw_hitl["type"],
        metadata=raw_hitl["metadata"],
        status=raw_hitl.get("status", HITLStatus.PENDING.value),
    )


def _format_sse(event: SSEEventType, **data: Any) -> str:
    """Format a Server-Sent Event frame."""
    payload = {"event": event.value, **data}
    return f"data: {json.dumps(payload)}\n\n"


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    deps: ERPDeps = Depends(get_erp_deps),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """Server-Sent Events (SSE) streaming endpoint for live token streaming and GenUI tool events."""
    is_safe, reason = validate_input_guardrails(payload.message, deps)
    if not is_safe:
        async def guardrail_error_gen() -> AsyncGenerator[str, None]:
            yield _format_sse(SSEEventType.ERROR, data=reason)

        return StreamingResponse(guardrail_error_gen(), media_type="text/event-stream")

    thread_id = _resolve_thread_id(payload.thread_id)
    await thread_service.assert_thread_access(
        thread_id=thread_id,
        user_id=deps.user_id,
        is_manager=deps.is_manager,
    )

    await thread_service.add_message(
        thread_id=thread_id,
        user_id=deps.user_id,
        role=MessageRole.USER,
        content=payload.message,
    )

    async def event_generator() -> AsyncGenerator[str, None]:
        yield _format_sse(SSEEventType.THREAD_INIT, thread_id=thread_id)

        result = await agent.execute_agent_turn(
            prompt=payload.message,
            deps=deps,
        )

        tool_badges = _build_tool_badges(result["tool_calls"])
        for badge in tool_badges:
            yield _format_sse(SSEEventType.TOOL_CALL, tool=badge.model_dump())

        hitl_dto = _build_hitl_dto(result.get("hitl_action"))
        if hitl_dto:
            yield _format_sse(SSEEventType.HITL_REQUIRED, action=hitl_dto.model_dump())

        sanitized_text = filter_output_guardrails(result["content"], deps)
        words = sanitized_text.split(" ")
        for i, word in enumerate(words):
            token = word + (" " if i < len(words) - 1 else "")
            yield _format_sse(SSEEventType.TEXT_DELTA, delta=token)

        msg = await thread_service.add_message(
            thread_id=thread_id,
            user_id=None,
            role=MessageRole.ASSISTANT,
            content=sanitized_text,
            tool_calls=tool_badges,
            hitl_action=hitl_dto,
        )

        yield _format_sse(SSEEventType.DONE, message_id=msg.id, thread_id=thread_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/sync", response_model=ChatResponseDTO)
async def chat_sync(
    payload: ChatRequest,
    deps: ERPDeps = Depends(get_erp_deps),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """Synchronous JSON endpoint for a single chat turn."""
    is_safe, reason = validate_input_guardrails(payload.message, deps)
    if not is_safe:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)

    thread_id = _resolve_thread_id(payload.thread_id)
    await thread_service.assert_thread_access(
        thread_id=thread_id,
        user_id=deps.user_id,
        is_manager=deps.is_manager,
    )

    await thread_service.add_message(
        thread_id=thread_id,
        user_id=deps.user_id,
        role=MessageRole.USER,
        content=payload.message,
    )

    result = await agent.execute_agent_turn(
        prompt=payload.message,
        deps=deps,
    )

    tool_badges = _build_tool_badges(result["tool_calls"])
    hitl_dto = _build_hitl_dto(result.get("hitl_action"))
    sanitized = filter_output_guardrails(result["content"], deps)

    msg = await thread_service.add_message(
        thread_id=thread_id,
        user_id=None,
        role=MessageRole.ASSISTANT,
        content=sanitized,
        tool_calls=tool_badges,
        hitl_action=hitl_dto,
    )

    return ChatResponseDTO(
        thread_id=thread_id,
        message_id=msg.id,
        role=MessageRole.ASSISTANT,
        content=sanitized,
        tool_calls=[tc.model_dump() for tc in tool_badges],
        hitl_action=hitl_dto.model_dump() if hitl_dto else None,
    )


@router.post("/resume", response_model=ChatResponseDTO)
async def resume_chat(
    payload: ResumeRequest,
    deps: ERPDeps = Depends(get_erp_deps),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """Resume a paused conversation following an ApprovalRequired decision or CallDeferred form submission."""
    await thread_service.ensure_thread(
        thread_id=payload.thread_id,
        user_id=deps.user_id,
    )
    if payload.approval:
        if not deps.is_manager:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Manager role required to approve or deny refunds exceeding the auto-approval threshold.",
            )

        if not payload.approval.approved:
            denial_reason = payload.approval.denial_reason or "No reason specified"
            denial_msg = f"Refund request denied by Manager {deps.user_id}: {denial_reason}."
            msg = await thread_service.add_message(
                thread_id=payload.thread_id,
                user_id=None,
                role=MessageRole.ASSISTANT,
                content=f"**Refund Request Denied**\n\n{denial_msg}",
            )
            return ChatResponseDTO(
                thread_id=payload.thread_id,
                message_id=msg.id,
                role=MessageRole.ASSISTANT,
                content=msg.content,
                tool_calls=[],
                hitl_action=None,
            )

        res = await agent.execute_agent_turn(
            prompt="Process approved refund",
            deps=deps,
            pre_approved_action=payload.approval,
        )
    elif payload.form_submission:
        submission_summary = ", ".join(f"{k}: {v}" for k, v in payload.form_submission.data.items())
        res = await agent.execute_agent_turn(
            prompt=f"Customer submitted return details for {payload.form_submission.order_id}: {submission_summary}",
            deps=deps,
            form_data=payload.form_submission,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either approval or form_submission must be provided to resume conversation.",
        )

    tool_badges = _build_tool_badges(res["tool_calls"])

    msg = await thread_service.add_message(
        thread_id=payload.thread_id,
        user_id=None,
        role=MessageRole.ASSISTANT,
        content=res["content"],
        tool_calls=tool_badges,
    )

    return ChatResponseDTO(
        thread_id=payload.thread_id,
        message_id=msg.id,
        role=MessageRole.ASSISTANT,
        content=msg.content,
        tool_calls=[tc.model_dump() for tc in tool_badges],
        hitl_action=None,
    )
