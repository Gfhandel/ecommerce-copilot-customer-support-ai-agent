"use client";

import React, { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { PRESET_PERSONAS, CustomerContextSidebar } from "@/features/support/CustomerContextSidebar";
import { ChatThread } from "@/features/chat/ChatThread";
import { EscalationBanner } from "@/features/support/EscalationBanner";
import { DocumentUploadModal } from "@/features/knowledge-base/DocumentUploadModal";
import { Persona } from "@/lib/types";
import { RefreshCw, Cpu, Layers } from "lucide-react";
import { Badge } from "@/components/ui/badge";

export default function Home() {
  const [currentPersona, setCurrentPersona] = useState<Persona>(PRESET_PERSONAS[0]);
  const [threadId] = useState<string>("th_demo_01");
  const [isEscalated, setIsEscalated] = useState(false);
  const [escalatedTicketId, setEscalatedTicketId] = useState<string | undefined>(undefined);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [, setActivePrompt] = useState<string | null>(null);

  const queryClient = useQueryClient();

  const handleRefresh = () => {
    queryClient.invalidateQueries();
  };

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden bg-background">
      {/* Global Navigation & Status Bar */}
      <header className="h-14 border-b border-border bg-card/70 backdrop-blur-md px-4 flex items-center justify-between shrink-0 select-none">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center text-primary-foreground font-black text-sm shadow-sm">
              <Layers className="w-4 h-4" />
            </div>
            <div>
              <h1 className="font-semibold text-sm tracking-tight flex items-center gap-1.5">
                Mini ERP & Customer Support Copilot
                <Badge variant="outline" className="text-[10px] py-0 text-primary border-primary/40 font-mono">
                  FastAPI + PostgreSQL + Pydantic AI
                </Badge>
              </h1>
              <span className="text-[10px] text-muted-foreground flex items-center gap-1">
                <Cpu className="w-2.5 h-2.5" /> Feature-First Vertical Slice Architecture
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-muted/60 border border-border/60">
            <span className="text-[11px] text-muted-foreground font-mono">Tenant:</span>
            <Badge variant="secondary" className="text-[10px] py-0 font-mono">
              {currentPersona.tenant_id}
            </Badge>
          </div>
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-muted/60 border border-border/60">
            <span className="text-[11px] text-muted-foreground font-mono">Thread:</span>
            <span className="font-mono text-[11px] font-semibold text-foreground">{threadId}</span>
          </div>
          <button
            onClick={handleRefresh}
            className="p-1.5 rounded-md hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
            title="Refresh TanStack Query Cache"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </header>

      {/* Main Dual-Pane Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Customer & ERP Context Sidebar */}
        <CustomerContextSidebar
          currentPersona={currentPersona}
          onSelectPersona={(p) => {
            setCurrentPersona(p);
            setIsEscalated(false);
          }}
          onOpenUploadModal={() => setIsUploadModalOpen(true)}
          onSelectPrompt={(p) => setActivePrompt(p)}
        />

        {/* Right Main Chat Thread Area */}
        <main className="flex-1 flex flex-col h-full overflow-hidden p-3 bg-muted/20">
          {/* Live Human Escalation Banner if triggered */}
          {isEscalated && (
            <EscalationBanner
              ticketId={escalatedTicketId}
              onDismiss={() => setIsEscalated(false)}
            />
          )}

          {/* Interactive Chat Thread with Infinite Scrollback & GenUI */}
          <div className="flex-1 rounded-xl border border-border overflow-hidden bg-card/50 shadow-sm flex flex-col">
            <ChatThread
              threadId={threadId}
              currentPersona={currentPersona}
              onEscalationStateChange={(esc, tId) => {
                setIsEscalated(esc);
                setEscalatedTicketId(tId);
                queryClient.invalidateQueries({ queryKey: ["tickets"] });
              }}
            />
          </div>
        </main>
      </div>

      {/* Knowledge Base Atomic Upload Modal */}
      <DocumentUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => {
          setIsUploadModalOpen(false);
          queryClient.invalidateQueries();
        }}
        currentPersona={currentPersona}
      />
    </div>
  );
}
