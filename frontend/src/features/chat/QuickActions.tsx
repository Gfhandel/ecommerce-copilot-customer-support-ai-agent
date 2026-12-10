import React from "react";
import {
  Sparkles,
  Package,
  Receipt,
  HelpCircle,
  ShieldAlert,
  FileText,
  UserCheck,
  CheckCheck,
  ClipboardList,
} from "lucide-react";
import { UserRole } from "@/lib/types";

interface QuickActionsProps {
  onSelectPrompt: (prompt: string) => void;
  disabled?: boolean;
  userRole?: UserRole;
}

const CUSTOMER_QUICK_PROMPTS = [
  {
    icon: Package,
    label: "Track ORD-1042",
    prompt: "Where is my order ORD-1042 and when will it arrive?",
  },
  {
    icon: Receipt,
    label: "Order ORD-2089",
    prompt: "Show details for order ORD-2089",
  },
  {
    icon: HelpCircle,
    label: "Return Policy (RAG)",
    prompt: "What is your return policy window and rules for electronics?",
  },
  {
    icon: ShieldAlert,
    label: "Refund $349 (HITL Gate)",
    prompt: "I need a refund of $349 for order ORD-2089",
  },
  {
    icon: FileText,
    label: "Return Form (CallDeferred)",
    prompt: "I need the return details form to submit a damaged item claim",
  },
  {
    icon: UserCheck,
    label: "Human Handover",
    prompt: "Please connect me with a human support agent",
  },
];

const MANAGER_QUICK_PROMPTS = [
  {
    icon: ClipboardList,
    label: "Pending Refunds",
    prompt: "List all pending refunds awaiting approval",
  },
  {
    icon: Package,
    label: "All Orders",
    prompt: "List all recent customer orders",
  },
  {
    icon: CheckCheck,
    label: "Approve All Pending",
    prompt: "Approve all pending refunds",
  },
  {
    icon: HelpCircle,
    label: "Return Policy",
    prompt: "What is our return and refund approval policy?",
  },
];

export function QuickActions({
  onSelectPrompt,
  disabled = false,
  userRole,
}: QuickActionsProps) {
  const prompts =
    userRole === UserRole.MANAGER ? MANAGER_QUICK_PROMPTS : CUSTOMER_QUICK_PROMPTS;

  return (
    <div className="flex items-center gap-1.5 overflow-x-auto py-2 px-1 no-scrollbar">
      <span className="text-[11px] text-muted-foreground flex items-center gap-1 shrink-0 font-medium mr-1">
        <Sparkles className="w-3 h-3 text-primary" /> Suggestions:
      </span>
      {prompts.map((item, idx) => {
        const Icon = item.icon;
        return (
          <button
            key={idx}
            onClick={() => onSelectPrompt(item.prompt)}
            disabled={disabled}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-muted/60 hover:bg-primary/10 hover:text-primary border border-border/60 transition-colors whitespace-nowrap text-muted-foreground disabled:opacity-50 disabled:pointer-events-none"
          >
            <Icon className="w-3 h-3" />
            <span>{item.label}</span>
          </button>
        );
      })}
    </div>
  );
}
