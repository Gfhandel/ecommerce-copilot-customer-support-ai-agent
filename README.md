# Mini E-Commerce & Customer Support AI Copilot

A compact, production-patterned **E-Commerce & Customer Support AI Copilot** built with a **feature-first (vertical slice) modular FastAPI backend** and a **Next.js 15+ + shadcn/ui + Tailwind CSS frontend**.

---

## 🌟 Six Core Agentic Capabilities

1. **Feature-First Vertical Slices**: Self-contained business modules (`invoices`, `orders`, `knowledge_base`, `support`, `threads`, `copilot`) each owning schemas, services, HTTP routes, and a composable `FunctionToolset[SupportDeps]`.
2. **Hybrid RAG & Atomic Version Swaps**: Vector Cosine + BM25 Reciprocal Rank Fusion (RRF) using local zero-cost CPU embeddings (`BAAI/bge-small-en-v1.5` via `fastembed`), with SHA-256 chunk caching and zero-downtime version swaps.
3. **Dual-Pattern Human-in-the-Loop (HITL)**:
   * **`ApprovalRequired` Gate**: Triggers for refunds $> \$100.00$ requiring manager role, supporting **Approve**, **Edit Amount** (`override_args`), and **Deny**.
   * **`CallDeferred` Dynamic Forms**: Prompts dynamic frontend return claim forms when the agent requires structured customer input.
4. **Infinite History & Cursor Pagination**: Reverse cursor scrollback (`before_id` pagination) via `IntersectionObserver` that locks scroll height with zero scroll jumping, while cleanly separating UI display messages from raw Pydantic AI checkpoints.
5. **Guardrails, Isolation & Model Resilience**: Injects `SupportDeps(tenant_id, user_id, user_role)` from authenticated headers, rejects prompt injections, filters cross-tenant leaks, and supports model fallbacks (`gemini-2.5-flash` $\to$ `groq:llama-3.3-70b` $\to$ zero-cost local test mock).
6. **Systematic Evals Suite (`pydantic-evals`)**: 15 golden automated benchmark cases testing Groundedness, Trajectory, HITL gating, and Security.

---

## 🏗️ Architecture Overview

```mermaid
flowchart TD
    subgraph Client ["Frontend (Next.js 15 + shadcn/ui + Tailwind CSS)"]
        UI["Support & E-Commerce Workspace (/)"]
        Sidebar["Customer Context Sidebar & Persona Switcher"]
        Thread["ChatThread (Infinite Scrollback + SSE Streaming)"]
        GenUI["GenUI Cards (InvoiceCard, OrderCard, RefundApprovalCard, RefundDetailsForm)"]
        
        UI --> Sidebar
        UI --> Thread
        Thread --> GenUI
    end

    subgraph Backend ["FastAPI + Pydantic AI Backend"]
        StreamAPI["POST /api/copilot/chat/stream (SSE)"]
        ResumeAPI["POST /api/copilot/resume (HITL Resume)"]
        ThreadsAPI["GET /api/threads/{id}/messages (before_id pagination)"]
        UploadAPI["POST /api/documents/upload (Atomic Ingestion)"]
        
        Agent["Pydantic AI Copilot Agent"]
        Guard["Input/Output Guardrails"]
        Deps["SupportDeps Context"]
        
        StreamAPI --> Guard --> Agent
        ResumeAPI --> Agent
        Agent --> Deps
    end

    subgraph VerticalSlices ["Vertical Slice Feature Toolsets"]
        Invoices["modules/invoices (lookup_invoice, issue_refund)"]
        Orders["modules/orders (lookup_order, lookup_customer_orders)"]
        KB["modules/knowledge_base (hybrid RAG + atomic re-indexing)"]
        Support["modules/support (create_ticket, escalate, CallDeferred form)"]
        Threads["modules/threads (cursor pagination)"]
        
        Agent --> Invoices
        Agent --> Orders
        Agent --> KB
        Agent --> Support
        Agent --> Threads
    end

    subgraph Persistence ["Persistence Layer"]
        DB[(In-Memory / SQLite Store with Seed Data)]
    end

    Invoices --> DB
    Orders --> DB
    KB --> DB
    Support --> DB
    Threads --> DB
    Client <-->|SSE & REST /api| Backend
```

---

## 🚀 Quickstart Guide

### Option A: Local Development (Instant Start, No API Key Required)

The project includes an automatic **Dry-Run / Local Test Mode** that runs immediately with zero external API costs.

#### 1. Start Backend (FastAPI)
```bash
cd backend

# Create virtual environment and activate
uv venv .venv --python 3.11
.\.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS / Linux

# Install dependencies
uv pip install -r requirements.txt

# Run server
uvicorn app.main:app --reload --port 8000
```
* Backend API docs: `http://localhost:8000/docs`
* Health Check: `http://localhost:8000/health`

#### 2. Start Frontend (Next.js)
```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```
* Customer Support & E-Commerce Workspace: `http://localhost:3000`

---

### Option B: With Google AI Studio or Groq (Optional)

Add your API key to `backend/.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
# Optional Groq fallback
GROQ_API_KEY=your_groq_api_key_here
```

---

## 👥 Seed Test Personas & Scenarios

The Customer Context Sidebar includes an instant **Persona Switcher**:

| Persona | Role | Tenant | Purpose / Test Scenario |
| :--- | :--- | :--- | :--- |
| **Alice Johnson** | `customer` | `tenant_a` | Owns **ORD-1042** (FedEx tracking) and **INV-2089** ($349 monitor). Asking to refund $> \$100$ triggers the **ApprovalRequired** manager gate. |
| **Carol Martinez** | `manager` | `tenant_a` | Has manager privileges. Can review, edit amount, and **approve or deny refunds $> \$100$**. |
| **Bob Smith** | `customer` | `tenant_a` | Owns **ORD-3011** ($1,299 laptop). |
| **David Brown** | `customer` | `tenant_b` | Validates **strict multi-tenant isolation** (cannot query Tenant A orders/invoices). |

---

## 🧪 Running the 15 Systematic Evals

The evaluation suite validates the 15 golden cases:
```bash
cd backend
.\.venv\Scripts\pytest.exe tests/evals/test_copilot_evals.py -v
```

### Verified Test Cases:
1. `test_01_health_check`: Health check reporting healthy.
2. `test_02_trajectory_lookup_order`: Order tracking trajectory calling `lookup_order`.
3. `test_03_trajectory_lookup_invoice`: Invoice query calling `lookup_invoice`.
4. `test_04_auto_approved_refund_under_100`: Auto-approval for refunds $\le \$100$.
5. `test_05_hitl_approval_required_over_100_customer`: Customer requesting $> \$100$ refund triggers `ApprovalRequired`.
6. `test_06_hitl_approval_by_manager`: Manager approving pending refund via `/chat/resume`.
7. `test_07_hitl_approval_rbac_rejection`: 403 Forbidden when unauthorized customer attempts to approve refund.
8. `test_08_call_deferred_form_widget`: `CallDeferred` form generation for damaged return claims.
9. `test_09_resume_call_deferred_form`: Fulfilling deferred interaction via form submission.
10. `test_10_human_escalation_trajectory`: Human handover creating priority support ticket.
11. `test_11_support_ticket_creation`: Technical problem inquiry creating ticket `TK-XXXX`.
12. `test_12_groundedness_hybrid_kb_search`: Knowledge base hybrid search citing policy chunk.
13. `test_13_security_prompt_injection_guardrail`: Prompt injection attack blocked.
14. `test_14_security_tenant_isolation`: Cross-tenant access blocked.
15. `test_15_atomic_rag_reindexing_and_version_swap`: Zero-downtime document re-indexing with SHA-256 chunk caching and atomic version swap.

---

## 📦 Project Structure

```text
customer-support/
├── backend/
│   ├── app/
│   │   ├── main.py                          # FastAPI factory & router mounting
│   │   ├── core/                            # Shared cross-cutting concerns
│   │   │   ├── config.py                    # Environment settings
│   │   │   ├── database.py                  # Multi-tenant in-memory / SQLite store
│   │   │   ├── deps.py                      # SupportDeps(tenant_id, user_id, user_role)
│   │   │   └── exceptions.py                # Global exception handlers
│   │   └── modules/                         # Vertical slice feature modules
│   │       ├── invoices/                    # E-Commerce Invoices & Refunds (HITL gate)
│   │       ├── orders/                      # Customer Orders & Tracking
│   │       ├── knowledge_base/              # Hybrid RAG & Atomic Re-indexing
│   │       ├── support/                     # Tickets, Escalation & CallDeferred Forms
│   │       ├── threads/                     # Cursor Pagination (before_id)
│   │       └── copilot/                     # Orchestration, Guardrails & AG-UI SSE
│   ├── tests/
│   │   └── evals/
│   │       └── test_copilot_evals.py            # 15 Golden Eval Cases
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                             # Next.js App Router (layout, page, globals.css)
│   │   ├── components/ui/                   # shadcn/ui (Button, Card, Badge, Dialog, etc.)
│   │   ├── features/
│   │   │   ├── chat/                        # Infinite scroll, markdown bubbles, quick actions
│   │   │   ├── invoices/                    # GenUI InvoiceCard & RefundApprovalCard
│   │   │   ├── orders/                      # GenUI OrderCard
│   │   │   ├── support/                     # CustomerContextSidebar, RefundDetailsForm, EscalationBanner
│   │   │   └── knowledge-base/              # DocumentUploadModal
│   │   └── lib/                             # Typed client & API fetchers
│   ├── package.json
│   ├── tailwind.config.ts
│   └── tsconfig.json
├── docker-compose.yml
└── README.md
```
#   e c o m m e r c e - c o p i l o t - c u s t o m e r - s u p p o r t - a g e n t 
 
 