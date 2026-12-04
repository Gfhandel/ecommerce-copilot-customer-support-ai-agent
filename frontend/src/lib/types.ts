export type UserRole = "customer" | "manager" | "support_agent";

export type Currency = "USD" | "EUR" | "GBP";
export type OrderStatus =
  | "PROCESSING"
  | "SHIPPED"
  | "IN_TRANSIT"
  | "DELIVERED"
  | "PARTIALLY_REFUNDED"
  | "REFUNDED";
export type TicketStatus = "OPEN" | "IN_PROGRESS" | "ESCALATED" | "RESOLVED";
export type TicketUrgency = "low" | "medium" | "high" | "critical";

export interface ToolExecutionBadge {
  tool_name: string;
  args: Record<string, any>;
  output?: any;
  status: "pending" | "running" | "completed" | "failed" | "approval_required" | "call_deferred";
}

export interface HITLAction {
  type: "approval_required" | "call_deferred";
  metadata: Record<string, any>;
  status: "pending" | "approved" | "denied" | "submitted";
}

export interface Message {
  id: string;
  thread_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  tool_calls: ToolExecutionBadge[];
  hitl_action?: HITLAction | null;
  created_at: string;
}

export interface PaginatedMessagesResponse {
  items: Message[];
  next_cursor: string | null;
  has_more: boolean;
  total_count: number;
}

export interface Persona {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  tier: string;
  tenant_id: string;
  description: string;
}

export interface OrderItem {
  id: string;
  product_id: string;
  product_name: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
}

export interface RefundRecord {
  id: string;
  order_id: string;
  amount: number;
  reason: string;
  approved_by?: string;
  auto_approved: boolean;
  stripe_refund_id?: string;
  stripe_status?: string;
  created_at: string;
}

export interface Order {
  id: string;
  tenant_id: string;
  customer_id: string;
  carrier: string;
  tracking_number: string;
  status: OrderStatus;
  items: OrderItem[];
  refunds?: RefundRecord[];
  total_amount: number;
  currency: Currency;
  refunded_amount?: number;
  estimated_delivery: string;
  created_at: string;
  tracking_url?: string;
}

export interface SupportTicket {
  id: string;
  tenant_id: string;
  customer_id: string;
  subject: string;
  category: string;
  description: string;
  urgency: TicketUrgency;
  status: TicketStatus;
  created_at: string;
  assigned_to?: string;
}
