import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, User, CheckCircle2, Clock, AlertTriangle } from "lucide-react";
import { Message, Persona } from "@/lib/types";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { OrderCard } from "@/features/orders/OrderCard";
import { RefundApprovalCard } from "@/features/orders/RefundApprovalCard";
import { RefundDetailsForm } from "@/features/support/RefundDetailsForm";

interface ChatMessageBubbleProps {
  message: Message;
  currentPersona: Persona;
  onDecideApproval: (decision: any) => void;
  onSubmitForm: (formData: any) => void;
  isStreaming?: boolean;
}

export function ChatMessageBubble({
  message,
  currentPersona,
  onDecideApproval,
  onSubmitForm,
  isStreaming = false,
}: ChatMessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 my-4 ${isUser ? "justify-end" : "justify-start"}`}>
      {/* Assistant Avatar */}
      {!isUser && (
        <Avatar className="w-8 h-8 rounded-lg bg-primary/10 text-primary border border-primary/20 shrink-0 mt-0.5">
          <AvatarFallback className="bg-primary text-primary-foreground font-bold text-xs">
            AI
          </AvatarFallback>
        </Avatar>
      )}

      <div className={`max-w-[85%] space-y-2 ${isUser ? "items-end" : "items-start"}`}>
        {/* User / Agent Header */}
        <div className="flex items-center gap-2 text-[11px] text-muted-foreground px-1">
          <span className="font-semibold">{isUser ? currentPersona.name : "Support Copilot"}</span>
          <span>•</span>
          <span>{message.created_at ? new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "Just now"}</span>
        </div>

        {/* Tool Execution Badges */}
        {message.tool_calls && message.tool_calls.length > 0 && (
          <div className="flex flex-wrap gap-1.5 py-1">
            {message.tool_calls.map((tc, idx) => (
              <Badge
                key={idx}
                variant="outline"
                className="text-[10px] bg-background/80 flex items-center gap-1 border-primary/30"
              >
                <CheckCircle2 className="w-3 h-3 text-emerald-500" />
                <span className="font-mono">{tc.tool_name}</span>
              </Badge>
            ))}
          </div>
        )}

        {/* Message Bubble Content */}
        <div
          className={`p-4 rounded-2xl text-sm leading-relaxed ${
            isUser
              ? "bg-primary text-primary-foreground rounded-tr-none shadow-sm"
              : "bg-card text-card-foreground border border-border/80 rounded-tl-none shadow-sm"
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="prose dark:prose-invert max-w-none text-xs sm:text-sm prose-p:leading-relaxed prose-pre:bg-muted/80 prose-pre:border prose-pre:border-border">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {/* GenUI Tool Cards: Orders */}
        {!isUser &&
          message.tool_calls?.map((tc, idx) => {
            if (tc.tool_name === "lookup_order" && tc.output && tc.output.id) {
              return <OrderCard key={`ord_${idx}`} order={tc.output} />;
            }
            return null;
          })}

        {/* HITL Action Gate: ApprovalRequired */}
        {!isUser && message.hitl_action?.type === "approval_required" && (
          <RefundApprovalCard
            metadata={message.hitl_action.metadata as any}
            currentPersona={currentPersona}
            onDecide={onDecideApproval}
            disabled={message.hitl_action.status !== "pending"}
          />
        )}

        {/* HITL Action Gate: CallDeferred */}
        {!isUser && message.hitl_action?.type === "call_deferred" && (
          <RefundDetailsForm
            metadata={message.hitl_action.metadata as any}
            onSubmit={onSubmitForm}
            disabled={message.hitl_action.status !== "pending"}
          />
        )}
      </div>

      {/* User Avatar */}
      {isUser && (
        <Avatar className="w-8 h-8 rounded-lg bg-secondary border border-border shrink-0 mt-0.5">
          <AvatarFallback className="bg-secondary text-secondary-foreground font-semibold text-xs">
            {currentPersona.name.slice(0, 2).toUpperCase()}
          </AvatarFallback>
        </Avatar>
      )}
    </div>
  );
}
