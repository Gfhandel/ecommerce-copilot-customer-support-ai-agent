import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Users,
  Package,
  Receipt,
  Ticket,
  UploadCloud,
  Loader2,
} from "lucide-react";
import { Persona } from "@/lib/types";
import { fetchOrders, fetchTickets } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";

export const PRESET_PERSONAS: Persona[] = [
  {
    id: "usr_alice",
    name: "Alice Johnson",
    email: "alice@techcorp.io",
    role: "customer",
    tier: "VIP Customer",
    tenant_id: "tenant_a",
    description: "Owns ORD-1042 ($84.50) & ORD-2089 ($349.00 monitor)",
  },
  {
    id: "usr_carol",
    name: "Carol Martinez",
    email: "carol.lead@techcorp.io",
    role: "manager",
    tier: "Support Manager",
    tenant_id: "tenant_a",
    description: "Manager Role — Authorized to approve refunds > $100",
  },
  {
    id: "usr_bob",
    name: "Bob Smith",
    email: "bob@acme.org",
    role: "customer",
    tier: "Standard Customer",
    tenant_id: "tenant_a",
    description: "Owns ORD-3011 ($1,299 laptop)",
  },
  {
    id: "usr_david",
    name: "David Brown",
    email: "david@globex.com",
    role: "customer",
    tier: "Isolated Tenant B",
    tenant_id: "tenant_b",
    description: "Tenant B customer — verifies cross-tenant isolation",
  },
];

interface CustomerContextSidebarProps {
  currentPersona: Persona;
  onSelectPersona: (persona: Persona) => void;
  onOpenUploadModal: () => void;
  onSelectPrompt: (prompt: string) => void;
}

export function CustomerContextSidebar({
  currentPersona,
  onSelectPersona,
  onOpenUploadModal,
  onSelectPrompt,
}: CustomerContextSidebarProps) {
  const isManager = currentPersona.role === "manager";

  // TanStack Query hooks for reactive ERP caching
  const { data: orders = [], isLoading: isLoadingOrders } = useQuery({
    queryKey: ["orders", currentPersona.id, currentPersona.tenant_id],
    queryFn: () => fetchOrders(currentPersona),
  });

  const { data: tickets = [], isLoading: isLoadingTickets } = useQuery({
    queryKey: ["tickets", currentPersona.id, currentPersona.tenant_id],
    queryFn: () => fetchTickets(currentPersona),
  });

  return (
    <aside className="w-80 border-r border-border bg-card/40 flex flex-col h-full overflow-hidden select-none">
      {/* Header & Persona Switcher */}
      <div className="p-4 border-b border-border bg-card/70 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-primary" />
            <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Active Persona
            </span>
          </div>
          <Badge variant={isManager ? "default" : "secondary"} className="text-[10px]">
            {currentPersona.role.toUpperCase()}
          </Badge>
        </div>

        <div className="space-y-1">
          <label className="text-[11px] text-muted-foreground font-medium">Switch Identity:</label>
          <select
            value={currentPersona.id}
            onChange={(e) => {
              const selected = PRESET_PERSONAS.find((p) => p.id === e.target.value);
              if (selected) onSelectPersona(selected);
            }}
            className="w-full rounded-md border border-input bg-background px-2.5 py-1.5 text-xs text-foreground font-medium shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
          >
            {PRESET_PERSONAS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.role}) - {p.tenant_id}
              </option>
            ))}
          </select>
          <p className="text-[10px] text-muted-foreground italic pt-0.5">
            {currentPersona.description}
          </p>
        </div>
      </div>

      {/* Scrollable Context Panels */}
      <div className="flex-1 overflow-y-auto p-4 space-y-5 text-xs">
        {/* Customer Profile Details */}
        <div className="space-y-2">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
            Context Profile
          </span>
          <div className="rounded-lg bg-background/80 p-3 border border-border/60 space-y-1.5">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Name:</span>
              <span className="font-medium text-foreground">{currentPersona.name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Email:</span>
              <span className="font-mono text-[11px]">{currentPersona.email}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Tenant:</span>
              <span className="font-mono font-semibold text-primary">{currentPersona.tenant_id}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Account Tier:</span>
              <span className="font-medium text-amber-600 dark:text-amber-400">{currentPersona.tier}</span>
            </div>
          </div>
        </div>

        <Separator />

        {/* Customer Recent Orders */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
              <Package className="w-3.5 h-3.5 text-primary" /> Recent Orders ({orders.length})
            </span>
            {isLoadingOrders && <Loader2 className="w-3 h-3 animate-spin text-muted-foreground" />}
          </div>
          {orders.length === 0 && !isLoadingOrders ? (
            <p className="text-[11px] text-muted-foreground italic">No orders found for this persona.</p>
          ) : (
            <div className="space-y-2">
              {orders.map((order) => (
                <div
                  key={order.id}
                  onClick={() => onSelectPrompt(`Where is my order ${order.id}?`)}
                  className="rounded-lg bg-background/80 p-2.5 border border-border/60 hover:border-primary/50 transition-colors cursor-pointer space-y-1"
                >
                  <div className="flex justify-between items-center">
                    <span className="font-semibold text-foreground font-mono">{order.id}</span>
                    <span className="font-mono font-bold text-foreground">
                      ${order.total_amount.toFixed(2)} {order.currency}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-[11px] text-muted-foreground truncate max-w-[150px]">
                      {order.items
                        .map((i) => (typeof i === "string" ? i : `${i.quantity}x ${i.product_name}`))
                        .join(", ")}
                    </span>
                    <Badge variant="outline" className="text-[10px] py-0">
                      {order.status}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <Separator />

        {/* Support Tickets */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
              <Ticket className="w-3.5 h-3.5 text-primary" /> Support Tickets ({tickets.length})
            </span>
            {isLoadingTickets && <Loader2 className="w-3 h-3 animate-spin text-muted-foreground" />}
          </div>
          {tickets.length === 0 && !isLoadingTickets ? (
            <p className="text-[11px] text-muted-foreground italic">No open tickets.</p>
          ) : (
            <div className="space-y-2">
              {tickets.map((t) => (
                <div
                  key={t.id}
                  className="rounded-lg bg-background/80 p-2.5 border border-border/60 space-y-1"
                >
                  <div className="flex justify-between items-center">
                    <span className="font-semibold font-mono text-foreground">{t.id}</span>
                    <Badge variant={t.status === "RESOLVED" ? "success" : "secondary"} className="text-[10px] py-0">
                      {t.status}
                    </Badge>
                  </div>
                  <div className="text-[11px] text-foreground font-medium truncate">{t.subject}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Footer Action: RAG Document Upload */}
      <div className="p-3 border-t border-border bg-card/60">
        <Button
          variant="outline"
          size="sm"
          onClick={onOpenUploadModal}
          className="w-full text-xs flex items-center justify-center gap-2"
        >
          <UploadCloud className="w-3.5 h-3.5 text-primary" /> Ingest Knowledge Base Doc
        </Button>
      </div>
    </aside>
  );
}
