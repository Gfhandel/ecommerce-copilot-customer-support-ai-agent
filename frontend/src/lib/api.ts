import {
  HITLAction,
  Message,
  Order,
  PaginatedMessagesResponse,
  Persona,
  SupportTicket,
  ToolExecutionBadge,
} from "./types";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000";

function getHeaders(persona: Persona): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-Tenant-ID": persona.tenant_id,
    "X-User-ID": persona.id,
    "X-User-Role": persona.role,
  };
}

export async function fetchMessages(
  threadId: string,
  beforeId: string | null = null,
  limit: number = 30,
  persona: Persona
): Promise<PaginatedMessagesResponse> {
  const params = new URLSearchParams({ limit: limit.toString() });
  if (beforeId) params.append("before_id", beforeId);

  const res = await fetch(`${BACKEND_URL}/api/threads/${threadId}/messages?${params.toString()}`, {
    headers: getHeaders(persona),
  });
  if (!res.ok) throw new Error("Failed to fetch messages");
  return res.json();
}

export async function fetchOrders(persona: Persona): Promise<Order[]> {
  const res = await fetch(`${BACKEND_URL}/api/orders`, {
    headers: getHeaders(persona),
  });
  if (!res.ok) throw new Error("Failed to fetch orders");
  return res.json();
}

export async function fetchTickets(persona: Persona): Promise<SupportTicket[]> {
  const res = await fetch(`${BACKEND_URL}/api/support/tickets`, {
    headers: getHeaders(persona),
  });
  if (!res.ok) throw new Error("Failed to fetch tickets");
  return res.json();
}

export async function resumeChat(
  threadId: string,
  body: { approval?: any; form_submission?: any },
  persona: Persona
): Promise<any> {
  const res = await fetch(`${BACKEND_URL}/api/copilot/resume`, {
    method: "POST",
    headers: getHeaders(persona),
    body: JSON.stringify({ thread_id: threadId, ...body }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to resume conversation" }));
    throw new Error(err.detail || "Resume request failed");
  }
  return res.json();
}

export async function uploadDocument(
  title: string,
  content: string,
  persona: Persona
): Promise<any> {
  const docId = `doc_${title.toLowerCase().replace(/[^a-z0-9]/g, "_")}`;
  const res = await fetch(`${BACKEND_URL}/api/documents/upload`, {
    method: "POST",
    headers: getHeaders(persona),
    body: JSON.stringify({
      document_id: docId,
      title,
      content,
    }),
  });
  if (!res.ok) throw new Error("Failed to upload document");
  return res.json();
}

export async function streamChatTurn(
  message: string,
  threadId: string,
  persona: Persona,
  callbacks: {
    onThreadInit?: (threadId: string) => void;
    onTextDelta?: (delta: string) => void;
    onToolCall?: (tool: ToolExecutionBadge) => void;
    onHITLRequired?: (action: HITLAction) => void;
    onDone?: (messageId: string, threadId: string) => void;
    onError?: (error: string) => void;
  }
) {
  try {
    const res = await fetch(`${BACKEND_URL}/api/copilot/chat/stream`, {
      method: "POST",
      headers: getHeaders(persona),
      body: JSON.stringify({
        thread_id: threadId,
        message,
      }),
    });

    if (!res.ok) {
      callbacks.onError?.(`Server responded with ${res.status}`);
      return;
    }

    const reader = res.body?.getReader();
    if (!reader) {
      callbacks.onError?.("No response body available to read stream");
      return;
    }

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith("data: ")) {
          try {
            const data = JSON.parse(trimmed.slice(6));
            if (data.event === "thread_init") {
              callbacks.onThreadInit?.(data.thread_id);
            } else if (data.event === "text_delta") {
              callbacks.onTextDelta?.(data.delta);
            } else if (data.event === "tool_call") {
              callbacks.onToolCall?.(data.tool);
            } else if (data.event === "hitl_required") {
              callbacks.onHITLRequired?.(data.action);
            } else if (data.event === "done") {
              callbacks.onDone?.(data.message_id, data.thread_id);
            } else if (data.event === "error") {
              callbacks.onError?.(data.data);
            }
          } catch (e) {
            console.error("Error parsing SSE event:", e);
          }
        }
      }
    }
  } catch (err: any) {
    callbacks.onError?.(err.message || "Network error");
  }
}
