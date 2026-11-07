# Feature Specification: 3-Layer Procurement & Spend Analytics Engine (LLM-Driven)

> **Feature Identifier**: `feature_procurement_3layer_analytics`  
> **Status**: Approved for Design & Formalization  
> **Target Release**: v0.2.0  
> **Document Location**: [`backend/specs/feature_procurement_3layer_analytics_spec.md`](file:///c:/My_Folder/Programming/MyProjects/data-insights/backend/specs/feature_procurement_3layer_analytics_spec.md)  
> **Scope**: Backend Analytical Engine (DuckDB Analytical Tools, Staged Gemini DeepAgent Pipeline, Self-Healing & Validation), API Contracts, Conversational Memory, and Frontend 3-Layer UX.

---

## 1. Executive Summary & Goals / Non-Goals

### 1.1 Executive Summary
Modern enterprise procurement teams (Category Managers, CPOs, AP Specialists) need more than retrospective dashboards. They require analytical intelligence that explains the underlying economic mechanisms (**Diagnostic**) and calculates prioritized, auditable cost-reduction actions (**Prescriptive**).

This specification evolves `data-insights` into a dedicated **3-Layer Procurement Analytics Engine**, fully powered by a staged **LLM DeepAgent** (Gemini 2.5 / Pro):
1. **Descriptive Layer (What Happened)**: Spend trajectory, Pareto ABC classification, tail-spend volumes, category/business-unit mix, and contract coverage.
2. **Diagnostic Layer (Why It Happened)**: Price-Volume-Mix (PVM) mathematical decomposition, cross-supplier price dispersion, contract leakage, and invoice/PO anomalies.
3. **Prescriptive Layer (What To Do)**: Quantified, prioritized savings levers (price harmonization, volume consolidation, payment term optimization) with auditable formulas, confidence bounds, and realization factors.

The architecture strictly adheres to a **computational division of labor**:
- **DuckDB computes every number**: Unit prices, volume variances, mix residuals, CV percentages, and savings opportunities are calculated deterministically via DuckDB analytical tools.
- **The LLM plans, reasons, and prescribes**: The LLM plans the tool execution sequence, interprets data structures, checks causality, contextualizes market implications, and composes executive narratives.
- **Dedicated LLM Architecture**: Rather than maintaining a parallel deterministic Mode B engine, the application operates exclusively as an **LLM-driven Agent** with robust error-handling, schema validation, and self-healing retry capabilities.

### 1.2 Core Architectural Principles
- **DuckDB Computes Every Number**: The LLM never calculates totals, percentages, variances, or savings formulas in-prompt. It plans tool calls, reads structured JSON outputs, and writes grounded narrative text.
- **Strict Evidence Grounding**: Every metric in the narrative references a stored `evidence_id` mapped to an executed DuckDB query.
- **Configurable Lever Playbook**: Prescriptive actions are derived via a deterministic playbook (`LeverPlaybook`) with explicit mathematical formulas, realization factors, and confidence scoring.
- **Dual-Track Prioritization**: Direct bottom-line savings and audit/compliance risks are separated into dedicated response objects.
- **Resilient Self-Healing**: If tool parameters fail or DuckDB returns an error, the agent loops back with error diagnostics to self-correct SQL parameters before responding.

### 1.3 Goals
- **G-1: Conversational Memory**: Multi-turn session tracking (`conversation_id`), preserving active filters, follow-up drill-downs, and context.
- **G-2: Canonical Schema & Capability Detection**: Semantic mapping of uploaded tabular data to procurement roles (`spend_amount`, `supplier`, `category`, `quantity`, `unit_price`, `dates`, `contract`) with user confirmation.
- **G-3: Deterministic Analytical Tooling**: In-process DuckDB tools for PVM decomposition, price dispersion, tail spend, contract leakage, and duplicate detection.
- **G-4: Three-Layer Response Delivery**: Complete coverage across Descriptive, Diagnostic, and Prescriptive layers in every query response.
- **G-5: Action Tracking & Savings Funnel**: Frontend cards enabling users to inspect, accept, dismiss, and track realization of identified savings opportunities.
- **G-6: Real-Time Pipeline Stage Streaming**: Server-Sent Events (SSE) streaming of internal backend milestones (`PLANNING`, `EXECUTING_TOOL`, `VALIDATING`, `COMPOSING`) to provide live UI visual progress while requests process.

### 1.4 Non-Goals
- **NG-1**: Parallel Deterministic Backup (Mode B). The architecture is streamlined around the LLM DeepAgent.
- **NG-2**: Direct ERP write-back (no automatic PO modification or SAP/Coupa contract edits).
- **NG-3**: Real-time event-driven streaming ingestion (ingestion remains micro-batch Parquet uploads).
- **NG-4**: Cross-client external market indexing or benchmarking against third-party commodity indices.

---

## 2. Assumptions & Open Questions

### 2.1 Assumptions
- *[Assumption-01] Primary Currency*: Default currency is `INR` (Indian Rupee, `₹`), configurable per dataset profile to `USD` (`$`) or `EUR` (`€`). Formatting conventions use Indian numbering (`Lakhs` / `Crores`) for INR and Western (`Thousands` / `Millions`) for USD.
- *[Assumption-02] Line-Item Granularity*: PVM and price dispersion require line-level PO/invoice records containing `quantity`, `unit_price`, and `uom`. When missing, capability detection automatically informs the LLM to restrict diagnostics to spend-only analytics.
- *[Assumption-03] In-Process DuckDB Capacity*: Datasets range between 10,000 and 5,000,000 rows. Queries execute within the existing 2GB in-memory constraint via vectorized Parquet scanning.
- *[Assumption-04] LLM Availability & Quota*: A valid Gemini API key is configured in the environment. High-availability retry handling with exponential backoff manages rate limits.

### 2.2 Open Questions & Defaults
1. **Fiscal Calendar Year**:
   - *Question*: Does the organization use standard calendar quarters (Jan–Dec) or Indian fiscal quarters (Q1 = Apr–Jun, Q4 = Jan–Mar)?
   - *Default Assumed*: Configurable in dataset profile; defaults to **April 1 start** when currency is `INR`.
2. **Contract Identification Method**:
   - *Question*: Is contract compliance determined by a boolean flag or a matching master agreement table?
   - *Default Assumed*: Evaluated as `is_contracted = TRUE OR contract_id IS NOT NULL`.
3. **Savings Realization Window**:
   - *Question*: Should annualized savings be estimated over 12 months or the historical observation window?
   - *Default Assumed*: Extrapolated to **365 days** based on the date span of the transaction file.

---

## 3. Personas & Key User Stories

### 3.1 Personas
- **P-1: Category Manager (Strategic Sourcing)**: Optimizes category spend, conducts vendor negotiations, and manages contract compliance.
- **P-2: Chief Procurement Officer (CPO)**: Tracks total spend trajectory, PVM decomposition, and savings realization funnels.
- **P-3: Accounts Payable (AP) & Audit Specialist**: Identifies duplicate billing, off-contract spend, payment terms gaps, and split POs.

### 3.2 Acceptance Criteria (Given / When / Then)

#### US-1: Period-over-Period Spend Decomposition (PVM)
> **Given** a dataset with `spend_amount`, `quantity`, `unit_price`, `category`, and `po_date`,  
> **When** the user asks: *"Why did our IT Hardware spend increase last quarter?"*,  
> **Then** the LLM agent orchestrates DuckDB PVM decomposition and returns a balanced waterfall chart where:  
> $$\Delta \text{Spend} \equiv \text{Price Effect} + \text{Volume Effect} + \text{Mix Effect} \pm 0.01\%$$  
> accompanied by root-cause bullet points and negotiation action cards.

#### US-2: Price Dispersion & Harmonization
> **Given** line items with `item_id`, `supplier_id`, and `unit_price`,  
> **When** the user asks: *"Where are we paying different prices for the same item?"*,  
> **Then** the LLM agent calls the price dispersion tool ($\text{CV} \ge 10\%$, $\ge 2$ suppliers) and generates an actionable "Price Harmonization" lever card with conservative, realistic, and aggressive savings ranges.

#### US-3: Multi-Turn Conversational Filtering
> **Given** an active conversation session with a previous tail-spend analysis,  
> **When** the user submits a follow-up: *"Now filter that to only uncontracted suppliers in North America"*,  
> **Then** the agent resolves the active session history, applies the filter criteria, and returns the updated 3-layer response without re-uploading data.

#### US-4: Compliance & Risk Identification
> **Given** invoice records with `supplier_id`, `spend_amount`, and `invoice_date`,  
> **When** the user queries for audit risks or duplicate disbursements,  
> **Then** the agent executes duplicate detection (same supplier + exact amount within 7 days) and outputs the findings into a dedicated `risk_compliance_findings` section.

---

## 4. Functional Requirements

| ID | Title | Description | Priority | Phase | Dependencies |
|:---|:---|:---|:---:|:---:|:---|
| **FR-001** | Canonical Spend Schema Mapping | Auto-map uploaded columns to standard roles (`spend_amount`, `supplier`, `category`, `item`, `qty`, `uom`, `unit_price`, `dates`, `contract`) using semantic heuristics and schema profiler. | Must Have | Phase 1 | Existing DuckDB Profiler |
| **FR-002** | User Mapping Confirmation UI | Interactive review modal allowing users to confirm or remap detected roles with preview rows. | Must Have | Phase 1 | FR-001 |
| **FR-003** | Capability Detection Engine | Flag supported analyses based on available columns (e.g., PVM disabled if `qty` is missing). | Must Have | Phase 1 | FR-001 |
| **FR-004** | Conversational Session Storage | PostgreSQL schema and API endpoints for persisting multi-turn conversation sessions, thread context, and active filters. | Must Have | Phase 1 | Existing `query_history` |
| **FR-005** | Deterministic Descriptive Tools | DuckDB analytical tools for Spend Overview, ABC/Pareto classification, Tail Spend breakdown, and Category/Supplier mix. | Must Have | Phase 1 | FR-001 |
| **FR-006** | Deterministic Diagnostic Tools | DuckDB analytical tools for PVM Waterfall, Price Dispersion (CV, VWAP), Contract Leakage, Split PO detection, and Duplicate Payments. | Must Have | Phase 2 | FR-005 |
| **FR-007** | Deterministic Prescriptive Playbook | Parameterized calculation engine executing savings formulas, realization factor bounds, confidence scoring, and action generation. | Must Have | Phase 2 | FR-006 |
| **FR-008** | Staged Agent Architecture | Orchestrate Gemini LLM through Planner $\rightarrow$ Execution $\rightarrow$ Validator $\rightarrow$ Composer stages with strict grounding checks. | Must Have | Phase 2 | FR-005, FR-007 |
| **FR-009** | Agent Error Handling & Self-Healing | Implement automatic retry loop in the agent for SQL parameter syntax errors or schema mismatches before returning errors. | Must Have | Phase 2 | FR-008 |
| **FR-010** | Three-Layer UI & Action Cards | Redesigned frontend displaying Descriptive, Diagnostic, and Prescriptive cards, ECharts waterfalls, and audit trails. | Must Have | Phase 2 | FR-008 |
| **FR-011** | Action Status & Savings Funnel | Workflow enabling users to Accept, Dismiss, or mark actions as "Realized", tracking potential vs accepted savings. | Should Have | Phase 3 | FR-010 |
| **FR-012** | Raw Evidence & Line-Item Drill-Through | Modal popup displaying the underlying transactional PO/invoice lines backing any chart slice or KPI metric. | Should Have | Phase 3 | FR-005 |
| **FR-013** | Sensitive Data Masking | Enforce strict regex-based and column-based PII/PCI redaction before schema or summary payloads reach LLM prompts. | Must Have | Phase 2 | FR-008 |
| **FR-014** | Real-Time SSE Pipeline Streaming | Deliver streaming updates of agent pipeline progress (`PLANNING`, `EXECUTING_TOOL`, `VALIDATING`, `COMPOSING`) to UI via Server-Sent Events (`POST /api/analysis/query/stream`). | Must Have | Phase 2 | FR-008 |

---

## 5. Target Architecture & Component Flows

### 5.1 Updated Flow Architecture (LLM-Driven)

```mermaid
flowchart TD
    subgraph UI ["Frontend (React / TypeScript)"]
        QB["Query Bar & Conversation History"]
        Stepper["⚡ Live Pipeline Activity Stepper (SSE)"]
        L1["Descriptive Layer (KPIs & Pareto)"]
        L2["Diagnostic Layer (PVM Waterfall & Gaps)"]
        L3["Prescriptive Layer (Prioritized Action Cards)"]
        EV["Evidence Drawer & Transaction Drill-Down"]
    end

    subgraph API ["FastAPI Routing Layer"]
        Router["/api/analysis/query/stream & /api/conversations"]
        SessionMgr["Session & Context Manager"]
        SSEStreamer["SSE EventSource Streamer"]
    end

    subgraph Agent ["DeepAgent Staged Orchestrator (app/agent/deep_agent.py)"]
        Planner["1. Intent & Capability Planner"]
        LLM["2. Gemini LLM (LangChain Google GenAI)"]
        Retry{"Self-Healing Check"}
        Validator["3. Output Grounding & Reconciliation Validator"]
        Composer["4. Executive Narrative Composer"]
    end

    subgraph Tools ["DuckDB Analytical Tool Catalogue (app/engine/spend_tools.py)"]
        T_DESC["Descriptive: Pareto, Overview, Tail Spend"]
        T_DIAG["Diagnostic: PVM, Price Dispersion, Duplicates, Leakage"]
        T_LEVER["Prescriptive: Savings Calculator & Prioritizer"]
    end

    subgraph Storage ["Data & Persistence Layer"]
        DuckDB[("In-Memory DuckDB (Parquet Scanner)")]
        PG[("PostgreSQL: Datasets, Sessions, Playbook Config, Actions")]
        Parquet[("Columnar Parquet Datasets")]
    end

    QB -->|User Prompt + conversation_id| Router
    Router --> SessionMgr
    SessionMgr --> Planner

    Planner -.->|SSE: stage=PLANNING| SSEStreamer
    Planner --> LLM

    LLM -->|Tool Calls| Tools
    Tools -.->|SSE: stage=EXECUTING_TOOL, tool=name| SSEStreamer
    Tools --> DuckDB
    DuckDB --> Parquet
    DuckDB -->|Results / Errors| Tools
    Tools -->|Structured Payload| Retry

    Retry -->|Error Detected| LLM
    Retry -->|Valid Payload| Validator
    Validator -.->|SSE: stage=VALIDATING| SSEStreamer
    Validator --> Composer
    Composer -.->|SSE: stage=COMPOSING| SSEStreamer
    Composer --> PG
    Composer -.->|SSE: stage=COMPLETED, data=QueryResponse| SSEStreamer

    SSEStreamer ==>|Real-time SSE Events| Stepper
    PG --> UI
    L1 & L2 & L3 & EV --- UI
```

### 5.2 Required Codebase Refactoring
1. [`app/agent/deep_agent.py`](file:///c:/My_Folder/Programming/MyProjects/data-insights/backend/app/agent/deep_agent.py):
   - Refactor `analyze_query()` into an explicit 4-stage pipeline: `plan()`, `execute_tools()`, `validate_evidence()`, and `compose()`.
   - Remove legacy fallback code branches, replacing them with self-healing retry and error reporting.
2. `app/engine/spend_tools.py` *(New Module)*:
   - Houses the deterministic DuckDB analytical tools (`get_spend_overview`, `get_pareto_abc`, `get_pvm_decomposition`, `get_price_dispersion`, `get_contract_leakage`, `get_duplicate_candidates`).
3. `app/engine/lever_playbook.py` *(New Module)*:
   - Contains mathematical logic for savings calculation, trigger thresholds, realization discounting, and confidence scoring.
4. `app/api/conversations.py` *(New Module)*:
   - Manages CRUD operations for multi-turn threads, contextual filters, and turn histories.
5. [`app/models/dataset.py`](file:///c:/My_Folder/Programming/MyProjects/data-insights/backend/app/models/dataset.py):
   - Extended with tables: `conversations`, `conversation_messages`, `playbook_config`, and `procurement_actions`.

---

## 6. Tool Specifications

### 6.1 Tool Catalogue Overview

| Tool Name | Layer | Primary Inputs | Return Schema / Metric |
|:---|:---:|:---|:---|
| `get_spend_overview` | Descriptive | `dataset_id`, `date_range`, `filters` | Total spend, invoice/PO count, vendor count, time series |
| `get_pareto_abc` | Descriptive | `dataset_id`, `dimension` ('supplier'\|'category'), `thresholds` | A/B/C tier counts, spend shares, Pareto curve |
| `get_tail_spend` | Descriptive | `dataset_id`, `spend_threshold_pct` (default 20%) | Small vendor count, total spend, transaction volume |
| `get_pvm_decomposition` | Diagnostic | `dataset_id`, `curr_period`, `prior_period` | $\Delta P, \Delta V, \Delta M$, reconciliation check, top item drivers |
| `get_price_dispersion` | Diagnostic | `dataset_id`, `min_transactions`, `cv_threshold` | Items with $\text{CV} \ge 10\%$, VWAP, Min vs Max price |
| `get_contract_leakage` | Diagnostic | `dataset_id`, `category` (opt) | Off-contract spend with contracted vendors, line item count |
| `get_duplicate_candidates` | Diagnostic | `dataset_id`, `window_days` (default 7) | Grouped candidate invoice pairs with identical vendor and amount |

---

### 6.2 Detailed Tool Specifications

#### Tool 1: `get_pvm_decomposition`
- **Purpose**: Decomposes total spend variance between two periods into Price Effect, Volume Effect, and Mix Effect.
- **Preconditions**: Dataset must map `spend_amount`, `quantity`, `unit_price`, `item_id`, and `date`.
- **Mathematical Formula**:
  - $\Delta P = \sum (P_{i,1} - P_{i,0}) \times Q_{i,1}$
  - $\Delta V = \sum (Q_{i,1} - Q_{i,0}) \times P_{i,0}$
  - $\Delta M = \Delta \text{Total Spend} - (\Delta P + \Delta V)$
  - Invariant Check: $\Delta \text{Total Spend} \equiv \Delta P + \Delta V + \Delta M$
- **DuckDB SQL**:
  ```sql
  WITH period_stats AS (
      SELECT 
          "item_id",
          SUM(CASE WHEN "po_date" BETWEEN :p0_start AND :p0_end THEN "spend_amount" ELSE 0 END) AS spend_0,
          SUM(CASE WHEN "po_date" BETWEEN :p0_start AND :p0_end THEN "quantity" ELSE 0 END) AS qty_0,
          SUM(CASE WHEN "po_date" BETWEEN :p1_start AND :p1_end THEN "spend_amount" ELSE 0 END) AS spend_1,
          SUM(CASE WHEN "po_date" BETWEEN :p1_start AND :p1_end THEN "quantity" ELSE 0 END) AS qty_1
      FROM read_parquet(:parquet_path)
      WHERE "po_date" BETWEEN :p0_start AND :p1_end
      GROUP BY "item_id"
      HAVING qty_0 > 0 AND qty_1 > 0
  ),
  pvm_calc AS (
      SELECT 
          "item_id",
          spend_0, spend_1,
          (spend_1 - spend_0) AS delta_spend,
          (spend_1 / qty_1) AS price_1,
          (spend_0 / qty_0) AS price_0,
          qty_0, qty_1,
          ((spend_1 / qty_1) - (spend_0 / qty_0)) * qty_1 AS price_effect,
          (qty_1 - qty_0) * (spend_0 / qty_0) AS volume_effect
      FROM period_stats
  )
  SELECT 
      ROUND(SUM(spend_0), 2) AS prior_spend,
      ROUND(SUM(spend_1), 2) AS current_spend,
      ROUND(SUM(delta_spend), 2) AS total_delta,
      ROUND(SUM(price_effect), 2) AS total_price_effect,
      ROUND(SUM(volume_effect), 2) AS total_volume_effect,
      ROUND(SUM(delta_spend) - SUM(price_effect) - SUM(volume_effect), 2) AS total_mix_effect,
      COUNT(DISTINCT "item_id") AS matched_items_count
  FROM pvm_calc;
  ```
- **Return JSON Schema**:
  ```json
  {
    "prior_period_spend": 125000000.0,
    "current_period_spend": 142000000.0,
    "total_variance": 17000000.0,
    "price_effect": 8500000.0,
    "volume_effect": 6000000.0,
    "mix_effect": 2500000.0,
    "reconciliation_check_pass": true,
    "top_price_increase_items": [
      {"item_id": "IT-MEM-001", "impact": 4200000.0, "price_change_pct": 14.5}
    ]
  }
  ```

#### Tool 2: `get_price_dispersion`
- **Purpose**: Identifies SKUs purchased at divergent price points across suppliers.
- **Preconditions**: Dataset must map `item_id`, `supplier_id`, `unit_price`, and `quantity`.
- **DuckDB SQL**:
  ```sql
  WITH item_pricing AS (
      SELECT 
          "item_id",
          "item_description",
          COUNT(*) AS transaction_count,
          COUNT(DISTINCT "supplier_id") AS supplier_count,
          SUM("quantity") AS total_volume,
          SUM("spend_amount") AS total_spend,
          SUM("spend_amount") / NULLIF(SUM("quantity"), 0) AS vwap,
          MIN("unit_price") AS min_price,
          MAX("unit_price") AS max_price,
          AVG("unit_price") AS avg_price,
          STDDEV_SAMP("unit_price") AS std_price
      FROM read_parquet(:parquet_path)
      WHERE "quantity" > 0 AND "unit_price" > 0
      GROUP BY "item_id", "item_description"
      HAVING COUNT(*) >= :min_transactions AND COUNT(DISTINCT "supplier_id") >= 2
  )
  SELECT 
      "item_id",
      "item_description",
      transaction_count,
      supplier_count,
      total_spend,
      ROUND(vwap, 2) AS vwap,
      ROUND(min_price, 2) AS min_price,
      ROUND(max_price, 2) AS max_price,
      ROUND((std_price / NULLIF(avg_price, 0)) * 100, 2) AS cv_percent,
      ROUND(total_spend - (total_volume * min_price), 2) AS max_harmonization_opportunity
  FROM item_pricing
  WHERE (std_price / NULLIF(avg_price, 0)) >= :cv_threshold
  ORDER BY max_harmonization_opportunity DESC
  LIMIT :limit;
  ```

#### Tool 3: `get_duplicate_candidates`
- **Purpose**: Identifies duplicate billing risks based on matching vendor and exact invoice amounts within a tight time window.
- **DuckDB SQL**:
  ```sql
  SELECT 
      a."invoice_id" AS invoice_a,
      b."invoice_id" AS invoice_b,
      a."supplier_id",
      a."spend_amount",
      a."invoice_date" AS date_a,
      b."invoice_date" AS date_b,
      ABS(DATEDIFF('day', a."invoice_date", b."invoice_date")) AS days_apart
  FROM read_parquet(:parquet_path) a
  JOIN read_parquet(:parquet_path) b 
    ON a."supplier_id" = b."supplier_id" 
   AND a."spend_amount" = b."spend_amount"
   AND a."invoice_id" < b."invoice_id"
  WHERE ABS(DATEDIFF('day', a."invoice_date", b."invoice_date")) <= :window_days
  ORDER BY a."spend_amount" DESC
  LIMIT 50;
  ```

---

## 7. Lever Playbook Specification

| Lever ID & Name | Trigger Thresholds (Configurable) | Savings / Benefit Formula | Realization Factor ($R_f$) | Confidence Score Rules | Suggested Owner |
|:---|:---|:---|:---:|:---|:---|
| **LEV-01: Price Harmonization** | SKU purchased from $\ge 2$ vendors with Price $\text{CV} \ge 10\%$ and Addressable Spend $\ge ₹2,00,000$. | $\sum \left( P_i - P_{\min} \right) \times Q_i$ | **Conservative**: 0.40<br>**Realistic**: 0.65<br>**Aggressive**: 0.85 | • 0.90 if $>5$ POs at $P_{\min}$<br>• 0.60 if $P_{\min}$ was one-off spot buy. | Sourcing Specialist |
| **LEV-02: Supplier Consolidation** | Category has $>10$ active vendors with Tail Spend $>25\%$ and top 2 vendors holding $<50\%$ share. | $\text{Tail Spend} \times \text{Rebate Discount Rate}$ (default 6.0%) | **Conservative**: 0.30<br>**Realistic**: 0.50<br>**Aggressive**: 0.70 | • 0.85 if items are standard commodities<br>• 0.40 if custom/engineered parts. | Category Manager |
| **LEV-03: Contract Leakage Elimination** | Spend off-contract with a vendor where active contract ID exists with lower agreed price. | $\sum (\text{Billed Unit Price} - \text{Contract Price}) \times Q$ | **Conservative**: 0.70<br>**Realistic**: 0.85<br>**Aggressive**: 0.95 | • 0.95 if item code precisely matches contract line item. | Procurement Ops / AP Lead |
| **LEV-04: Payment Terms Optimization** | Invoices paid with terms $<45$ days (e.g., Net 15/30) where industry standard is 60 days. | $\text{Annual Spend} \times \frac{\Delta \text{Days}}{365} \times \text{WACC}$ (default WACC 9.5%) | **Conservative**: 0.50<br>**Realistic**: 0.75<br>**Aggressive**: 0.90 | • 0.90 if top quartile vendors already accept Net 60. | Treasury & AP Manager |
| **LEV-05: Duplicate Recovery** | Exact match supplier + amount within 7 days with differing invoice IDs. | $100\% \times \text{Duplicate Invoice Value}$ | **Conservative**: 0.80<br>**Realistic**: 0.95<br>**Aggressive**: 1.00 | • 1.00 upon PO line-item duplicate verification. | Internal Audit / AP Lead |
| **LEV-06: Split PO Aggregation** | $\ge 3$ POs issued to same vendor within 48 hours, each below ₹5,00,000 threshold. | $\text{Admin Cost per PO} \times N_{\text{excess}}$ (e.g., ₹2,500/PO) + volume discount (1.5%) | **Conservative**: 0.50<br>**Realistic**: 0.70<br>**Aggressive**: 0.85 | • 0.80 if buyer ID is identical. | Compliance Lead |

---

## 8. Data Model & Database DDL

### 8.1 Canonical Spend Mapping

| Canonical Field | Description | Target Data Type | Mandatory / Optional |
|:---|:---|:---|:---:|
| `spend_amount` | Monetary transaction amount | `DECIMAL(18,4)` | **Mandatory** |
| `po_date` / `invoice_date` | Date of purchase order or invoice | `DATE` / `TIMESTAMP` | **Mandatory** |
| `supplier_id` / `supplier_name` | Unique vendor ID and legal name | `VARCHAR(255)` | **Mandatory** |
| `category` | Taxonomy Category Level 1 / Level 2 | `VARCHAR(255)` | Recommended |
| `item_id` / `item_description` | SKU, part number, or material description | `VARCHAR(255)` | Recommended (for PVM) |
| `quantity` | Physical units purchased | `DECIMAL(18,4)` | Optional (Required for PVM) |
| `unit_price` | Price per unit of measure | `DECIMAL(18,4)` | Optional (Required for PVM) |
| `uom` | Unit of measure (EA, KG, M, BOX) | `VARCHAR(50)` | Optional |
| `is_contracted` | Flag indicating whether spend was under contract | `BOOLEAN` | Optional |
| `payment_terms` | Payment terms string (e.g., "NET 30", "NET 60") | `VARCHAR(50)` | Optional |
| `currency` | 3-letter ISO code (INR, USD, EUR) | `VARCHAR(3)` | Optional (Default INR) |

### 8.2 PostgreSQL DDL Migrations

```sql
-- 1. Extend datasets table with canonical schema mappings & profile
ALTER TABLE datasets ADD COLUMN IF NOT EXISTS canonical_mapping JSONB DEFAULT '{}'::jsonb;
ALTER TABLE datasets ADD COLUMN IF NOT EXISTS capabilities JSONB DEFAULT '{}'::jsonb;
ALTER TABLE datasets ADD COLUMN IF NOT EXISTS base_currency VARCHAR(10) DEFAULT 'INR';

-- 2. Multi-turn Conversational Context
CREATE TABLE IF NOT EXISTS conversations (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    active_filters JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS conversation_messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    query_id VARCHAR(36) REFERENCES query_history(id) ON DELETE SET NULL,
    role VARCHAR(20) NOT NULL, -- 'user', 'assistant', 'system'
    content TEXT NOT NULL,
    evidence_payload JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Extend query_history to store explicit 3-layer response structure
ALTER TABLE query_history ADD COLUMN IF NOT EXISTS conversation_id VARCHAR(36) REFERENCES conversations(id) ON DELETE SET NULL;
ALTER TABLE query_history ADD COLUMN IF NOT EXISTS descriptive_payload JSONB DEFAULT '{}'::jsonb;
ALTER TABLE query_history ADD COLUMN IF NOT EXISTS diagnostic_payload JSONB DEFAULT '{}'::jsonb;
ALTER TABLE query_history ADD COLUMN IF NOT EXISTS prescriptive_payload JSONB DEFAULT '{}'::jsonb;
ALTER TABLE query_history ADD COLUMN IF NOT EXISTS evidence_queries JSONB DEFAULT '[]'::jsonb;

-- 4. Playbook Configuration & Custom Overrides
CREATE TABLE IF NOT EXISTS playbook_config (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) REFERENCES datasets(id) ON DELETE CASCADE,
    lever_id VARCHAR(50) NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE,
    parameters JSONB NOT NULL, -- e.g., {"wacc_rate": 0.095, "min_cv": 10.0}
    realization_factors JSONB NOT NULL DEFAULT '{"conservative": 0.4, "realistic": 0.65, "aggressive": 0.85}'::jsonb,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 5. Prescriptive Procurement Actions & Opportunity Tracking
CREATE TABLE IF NOT EXISTS procurement_actions (
    id VARCHAR(36) PRIMARY KEY,
    dataset_id VARCHAR(36) NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    query_id VARCHAR(36) REFERENCES query_history(id) ON DELETE SET NULL,
    lever_id VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    supplier_id VARCHAR(100),
    status VARCHAR(30) DEFAULT 'IDENTIFIED', -- 'IDENTIFIED', 'ACCEPTED', 'DISMISSED', 'REALIZED'
    addressable_spend NUMERIC(18, 2) NOT NULL,
    expected_savings NUMERIC(18, 2) NOT NULL,
    confidence_score NUMERIC(5, 2) NOT NULL,
    effort_tier VARCHAR(20) DEFAULT 'MEDIUM', -- 'LOW', 'MEDIUM', 'HIGH'
    action_details JSONB NOT NULL,
    dismissal_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conversations_dataset ON conversations(dataset_id);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON conversation_messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_actions_status ON procurement_actions(status);
```

---

## 9. API Contract: `POST /api/analysis/query`

### 9.1 Request Schema
```json
{
  "dataset_id": "8f3b1e22-6b3a-4a2a-bc91-23a96898d011",
  "conversation_id": "c108e421-4321-4999-a111-998877665544",
  "prompt": "Why did our spend increase last quarter and what can we do to control it?",
  "active_filters": {
    "category": ["IT Hardware", "Telecom"]
  }
}
```

### 9.2 Worked Response Example
```json
{
  "query_id": "q-90218-abc",
  "conversation_id": "c108e421-4321-4999-a111-998877665544",
  "status": "success",
  "execution_time_ms": 38.4,
  "currency": "INR",

  "descriptive": {
    "summary": "Total spend in Q3 was ₹14.20 Cr, reflecting an increase of ₹1.70 Cr (+13.6%) compared to Q2 (₹12.50 Cr). Spending was heavily concentrated in IT Hardware (64% of total).",
    "kpi_metrics": [
      {"label": "Current Spend (Q3)", "value": "₹14.20 Cr", "change_pct": 13.6},
      {"label": "Prior Spend (Q2)", "value": "₹12.50 Cr", "change_pct": null},
      {"label": "Active Suppliers", "value": "42", "change_pct": 5.0},
      {"label": "Spend Under Contract", "value": "71.4%", "change_pct": -4.2}
    ],
    "chart": {
      "chart_type": "bar",
      "title": "Quarterly Spend by Category",
      "echarts_options": {
        "tooltip": {"trigger": "axis"},
        "xAxis": {"type": "category", "data": ["IT Hardware", "Telecom", "Cloud Services"]},
        "series": [{"name": "Spend", "type": "bar", "data": [9088000, 3112000, 2000000]}]
      }
    }
  },

  "diagnostic": {
    "headline": "Spend growth was primarily driven by price increases (+₹85.0 L) and volume expansion (+₹60.0 L), while mix shifts contributed +₹25.0 L.",
    "root_cause_breakdown": [
      "Price Variance: 50.0% of the increase was due to higher unit prices paid for Enterprise SSDs and RAM modules across spot vendors.",
      "Volume Variance: 35.3% resulted from 240 additional laptop workstation procurements during hiring ramp-up.",
      "Contract Leakage: ₹38.5 Lakhs was spent with off-contract distributors despite active master agreements."
    ],
    "reconciliation": {
      "prior_spend": 125000000.0,
      "current_spend": 142000000.0,
      "price_effect": 8500000.0,
      "volume_effect": 6000000.0,
      "mix_effect": 2500000.0,
      "unexplained_residual": 0.0,
      "is_balanced": true
    },
    "waterfall_chart": {
      "chart_type": "waterfall",
      "title": "Price-Volume-Mix Spend Decomposition",
      "echarts_options": {
        "tooltip": {"trigger": "axis"},
        "xAxis": {"type": "category", "data": ["Q2 Spend", "Price Effect", "Volume Effect", "Mix Effect", "Q3 Spend"]},
        "series": [
          {"type": "bar", "stack": "total", "data": [0, 125000000, 133500000, 139500000, 0]},
          {"type": "bar", "stack": "total", "data": [125000000, 8500000, 6000000, 2500000, 142000000]}
        ]
      }
    }
  },

  "prescriptive": {
    "total_addressable_spend": 21500000.0,
    "total_expected_savings": 2240000.0,
    "actions": [
      {
        "action_id": "act-01",
        "lever_id": "LEV-01",
        "title": "Harmonize Enterprise SSD Pricing to Preferred Vendor Benchmark",
        "category": "IT Hardware",
        "impact_rank": 1,
        "addressable_spend": 7400000.0,
        "expected_savings": 890000.0,
        "savings_range": {"conservative": 550000.0, "realistic": 890000.0, "aggressive": 1150000.0},
        "confidence_score": 0.88,
        "effort_tier": "LOW",
        "suggested_owner": "IT Sourcing Lead",
        "causality_caveat": "Assumes vendor agrees to volume extension of existing minimum price tier without renegotiating baseline terms.",
        "kpi_to_monitor": "Median SKU Unit Price Variance (Target CV < 5%)"
      },
      {
        "action_id": "act-02",
        "lever_id": "LEV-03",
        "title": "Reroute Off-Contract Laptop Orders to Master Contract Vendor",
        "category": "IT Hardware",
        "impact_rank": 2,
        "addressable_spend": 3850000.0,
        "expected_savings": 620000.0,
        "savings_range": {"conservative": 480000.0, "realistic": 620000.0, "aggressive": 720000.0},
        "confidence_score": 0.95,
        "effort_tier": "LOW",
        "suggested_owner": "Procurement Operations",
        "causality_caveat": "Enforcing portal catalog requisitions will eliminate maverick purchases immediately.",
        "kpi_to_monitor": "Contract Compliance Rate (% Spend Under Contract)"
      }
    ],
    "risk_compliance_findings": [
      {
        "type": "DUPLICATE_INVOICE_CANDIDATE",
        "severity": "HIGH",
        "description": "Potential duplicate invoice of ₹4,85,000 detected with Vendor TechSol on 14-Aug and 18-Aug.",
        "recovery_potential": 485000.0,
        "line_identifiers": ["INV-889102", "INV-889145"]
      }
    ]
  },

  "evidence_queries": [
    {
      "evidence_id": "ev-01",
      "tool_called": "get_pvm_decomposition",
      "sql_executed": "SELECT ROUND(SUM(price_effect), 2) AS total_price_effect...",
      "duration_ms": 12.1
    }
  ],

  "suggested_follow_ups": [
    "Which specific suppliers caused the highest price variance for IT Hardware?",
    "Show me the duplicate invoices detected for TechSol.",
    "Simulate the working capital gain if we move Telecom payment terms to Net 60."
  ]
}
```

### 9.3 Streaming API Contract: `POST /api/analysis/query/stream` (Server-Sent Events)

To keep the UI informed in real time during multi-second LLM planning and analytical execution, this endpoint emits a stream of Server-Sent Events (`text/event-stream`).

#### Event Stream Protocol

| Event Name | Emitted At | Payload Structure |
|:---|:---|:---|
| `stage_start` | Entering a major pipeline phase | `{"stage": "PLANNING" \| "EXECUTING_TOOLS" \| "VALIDATING" \| "COMPOSING", "message": "...", "timestamp_ms": 1729810000}` |
| `tool_start` | Agent begins running a DuckDB tool | `{"tool": "get_pvm_decomposition", "input_summary": "Q2 vs Q3 decomposition", "timestamp_ms": 1729810005}` |
| `tool_complete`| DuckDB finishes query execution | `{"tool": "get_pvm_decomposition", "duration_ms": 14.2, "rows_scanned": 124800, "status": "success"}` |
| `validation` | Mathematical check complete | `{"is_balanced": true, "delta_pvm": 0.0, "message": "PVM balanced with 0.00 residual"}` |
| `final_result` | Composer outputs full JSON | Complete `QueryResponse` JSON object (identical to Section 9.2) |
| `error` | Failure encountered | `{"error_code": "DUCKDB_ERROR", "message": "...", "can_retry": false}` |

#### Example Raw SSE Wire Format
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive

event: stage_start
data: {"stage": "RESOLVING_CONTEXT", "message": "Resolving session history & active category filters..."}

event: stage_start
data: {"stage": "PLANNING", "message": "Classifying intent and verifying column capabilities..."}

event: tool_start
data: {"tool": "get_pvm_decomposition", "message": "Calculating Price, Volume, and Mix effects in DuckDB..."}

event: tool_complete
data: {"tool": "get_pvm_decomposition", "duration_ms": 14.2, "status": "success"}

event: tool_start
data: {"tool": "get_price_dispersion", "message": "Evaluating SKU price dispersion across suppliers..."}

event: tool_complete
data: {"tool": "get_price_dispersion", "duration_ms": 9.8, "status": "success"}

event: stage_start
data: {"stage": "VALIDATING", "message": "Reconciling PVM mathematical invariants..."}

event: validation
data: {"is_balanced": true, "delta_pvm": 0.0}

event: stage_start
data: {"stage": "COMPOSING", "message": "Composing 3-layer narrative and ECharts visualizations..."}

event: final_result
data: {"query_id": "q-90218-abc", "status": "success", ...}
```

---

## 10. System Prompts & Grounding Design

### 10.1 Staged DeepAgent Orchestration
The query orchestrator in [`app/agent/deep_agent.py`](file:///c:/My_Folder/Programming/MyProjects/data-insights/backend/app/agent/deep_agent.py) executes sequentially:
1. **Planner**: Resolves conversational context and maps intent to tool executions.
2. **Tool Runner**: Calls deterministic DuckDB analytical tools.
3. **Validator**: Reconciles mathematical equations (e.g., PVM balance) and verifies evidence mappings.
4. **Composer**: Synthesizes the structured JSON payload without calculating any new numbers.

### 10.2 System Prompt Specification
```text
You are the Senior Enterprise Procurement & Spend Analytics Agent.
You operate as an auditable reasoning and interpretation engine.

STRICT OPERATING PRINCIPLES:
1. NEVER CALCULATE OR ESTIMATE NUMBERS. Every metric, percentage, variance, and financial total MUST be extracted directly from the deterministic tool output payloads provided in the context.
2. THREE-LAYER MANDATE: Every response must deliver:
   - Descriptive: What happened (Spend volume, trajectory, ABC mix).
   - Diagnostic: Why it happened (PVM price/volume/mix decomposition, root causes).
   - Prescriptive: What to do (Prioritized, quantified lever actions with confidence and effort).
3. EVIDENCE GROUNDING: Every claim in your narrative must reference the tool output field from which it was derived.
4. SEPARATE VALUE CREATION FROM COMPLIANCE: Savings recommendations must never be mixed with fraud/audit/compliance findings (such as duplicate payments or split POs). Compliance findings go into risk_compliance_findings.
5. NO UNSUPPORTED CLAIMS: If a metric or causal relationship is not verified by data, explicitly state it as a hypothesis or causality caveat.
```

---

## 11. Validation and Guardrail Rules

1. **Reconciliation Invariant Check**:
   $$\left| \Delta \text{Spend} - (\Delta P + \Delta V + \Delta M) \right| \le 0.01$$
   If this check fails, the diagnostic payload is flagged with `"is_balanced": false` and falls back to aggregate spend variance.
2. **Grounding Verification Engine**:
   - The response generator verifies that every currency number in the composed narrative text matches an exact value in the tool output JSON. Unmatched numbers trigger a validator rejection and repair turn.
3. **Threshold & Sample Size Guardrail**:
   - Price dispersion requires $\ge 2$ unique suppliers and $\ge 5$ total transactions for a SKU before triggering recommendations.
   - PVM decomposition requires $>0$ quantity in both periods for matched items.
4. **Sensitive Data Protection**:
   - Supplier tax IDs (GSTIN/PAN/SSN), bank account numbers, and credit card patterns are masked via regex before passing table summaries to the LLM context.
5. **Execution Safety Limits**:
   - Maximum query execution time: 8,000 ms.
   - Maximum rows returned to LLM context: 100 rows per tool.
   - SQL safety: DDL/DML rejection rule (`DROP`, `ALTER`, `TRUNCATE`, `UPDATE`, `INSERT`).

---

## 12. Frontend UI / UX Specification

### 12.1 Layout Architecture
- **Layer 1: Descriptive Section**: KPI Metric Strip (Total Spend, Period Change %, Active Suppliers, % Under Contract) + Category/Supplier Mix Chart.
- **Layer 2: Diagnostic Section**: Root-Cause Breakdown narrative + Interactive Apache ECharts PVM Waterfall.
- **Layer 3: Prescriptive Section**:
  - **Opportunity Funnel**: Addressable $\rightarrow$ Expected $\rightarrow$ Accepted $\rightarrow$ Realized.
  - **Action Cards Grid**: Impact Rank, Action Title, Savings Range (Conservative/Realistic/Aggressive), Confidence Score, Owner, and Accept/Dismiss buttons.
  - **Risk & Compliance Callouts**: Dedicated cards for Duplicate Invoices, Split POs, and Maverick Spend.
- **Footer Tray**: "Show SQL / Evidence" toggle drawer and "Export Audit Pack (PDF/CSV)" button.

### 12.2 ECharts Waterfall Skeleton
```typescript
export const getPVMWaterfallOption = (pvm: {
  prior_spend: number;
  price_effect: number;
  volume_effect: number;
  mix_effect: number;
  current_spend: number;
}) => ({
  title: { text: 'Price-Volume-Mix Spend Decomposition', textStyle: { color: '#f3f4f6' } },
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  xAxis: {
    type: 'category',
    data: ['Prior Spend', 'Price Effect', 'Volume Effect', 'Mix Effect', 'Current Spend'],
    axisLabel: { color: '#9ca3af' }
  },
  yAxis: { type: 'value', axisLabel: { color: '#9ca3af' } },
  series: [
    {
      name: 'Base',
      type: 'bar',
      stack: 'total',
      itemStyle: { borderColor: 'transparent', color: 'transparent' },
      data: [0, pvm.prior_spend, pvm.prior_spend + pvm.price_effect, pvm.prior_spend + pvm.price_effect + pvm.volume_effect, 0]
    },
    {
      name: 'Variance',
      type: 'bar',
      stack: 'total',
      data: [
        pvm.prior_spend,
        { value: pvm.price_effect, itemStyle: { color: pvm.price_effect > 0 ? '#ef4444' : '#10b981' } },
        { value: pvm.volume_effect, itemStyle: { color: pvm.volume_effect > 0 ? '#f59e0b' : '#3b82f6' } },
        { value: pvm.mix_effect, itemStyle: { color: pvm.mix_effect > 0 ? '#8b5cf6' : '#06b6d4' } },
        pvm.current_spend
      ]
    }
  ]
});
```

### 12.3 Live Pipeline Activity Stepper Component (React / TypeScript)

When streaming is initiated via `POST /api/analysis/query/stream`, the UI replaces standard loading spinners with an interactive glassmorphic progress card directly below the query bar. This visualizes the active pipeline milestone, elapsed timer, and tool-level DuckDB execution latencies in real time.

```typescript
export interface PipelineStreamEvent {
  stage: 'RESOLVING_CONTEXT' | 'PLANNING' | 'EXECUTING_TOOLS' | 'VALIDATING' | 'COMPOSING' | 'COMPLETED';
  message: string;
  tool?: string;
  duration_ms?: number;
  is_balanced?: boolean;
}

export const LivePipelineStepper: React.FC<{
  currentStage: string;
  events: PipelineStreamEvent[];
  elapsedMs: number;
}> = ({ currentStage, events, elapsedMs }) => {
  const stages = [
    { key: 'PLANNING', label: '1. Intent & Capability Planning' },
    { key: 'EXECUTING_TOOLS', label: '2. DuckDB Analytical Queries' },
    { key: 'VALIDATING', label: '3. Mathematical Reconciliation' },
    { key: 'COMPOSING', label: '4. Executive Synthesis' }
  ];

  return (
    <div className="bg-slate-900/80 backdrop-blur-md border border-indigo-500/30 rounded-xl p-5 mb-6 shadow-2xl">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-3 w-3 bg-indigo-500" />
          </div>
          <span className="text-sm font-semibold text-indigo-200">
            AI DeepAgent Analytical Engine Active
          </span>
        </div>
        <span className="text-xs font-mono text-slate-400 bg-slate-800/80 px-2.5 py-1 rounded-md">
          {(elapsedMs / 1000).toFixed(2)}s elapsed
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-3 mb-4">
        {stages.map((st, idx) => {
          const isDone = stages.findIndex(s => s.key === currentStage) > idx;
          const isCurrent = currentStage === st.key;
          return (
            <div
              key={st.key}
              className={`p-3 rounded-lg border text-xs flex items-center gap-2.5 transition-all ${
                isDone
                  ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300'
                  : isCurrent
                  ? 'bg-indigo-950/50 border-indigo-500 text-indigo-200 ring-1 ring-indigo-500/50'
                  : 'bg-slate-950/40 border-slate-800 text-slate-500'
              }`}
            >
              {isDone ? '✓' : isCurrent ? '⚡' : '○'}
              <span className="font-medium">{st.label}</span>
            </div>
          );
        })}
      </div>

      {/* Dynamic Tool Run Feed */}
      <div className="space-y-1.5 max-h-32 overflow-y-auto font-mono text-xs text-slate-300 bg-black/40 p-3 rounded-lg border border-slate-800/80">
        {events.map((ev, i) => (
          <div key={i} className="flex items-center justify-between">
            <span className="flex items-center gap-2">
              <span className="text-indigo-400">›</span> {ev.message}
            </span>
            {ev.duration_ms !== undefined && (
              <span className="text-emerald-400 font-semibold">{ev.duration_ms}ms</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
```

---

## 13. Error Handling, Self-Healing, and Resilience Specification

Because the architecture relies exclusively on the LLM DeepAgent, robustness is achieved through multi-layered self-healing and recovery:

1. **Tool Invocation Self-Correction Loop**:
   - If a tool fails due to malformed parameters (e.g., date formatting, missing filter key), the exception payload is fed back to the LLM agent context within the active turn:
     ```json
     {"tool_status": "error", "message": "DuckDBQueryError: column 'qty' does not exist in parquet. Did you mean 'quantity'?"}
     ```
   - The agent inspects `columns_metadata` and issues a corrected tool call (up to 2 retry attempts).
2. **JSON Output Schema Auto-Repair**:
   - The composer stage validates the final LLM output against the Pydantic `QueryResponse` model.
   - If minor JSON formatting errors occur (e.g., trailing commas, unescaped quotes), a lightweight JSON-repair parser normalizes the payload.
3. **API Rate Limiting & Timeout Mitigation**:
   - Gemini API calls implement exponential backoff with jitter (initial retry 500ms, max 3 attempts).
   - If external LLM requests exceed the 10-second timeout budget, a structured HTTP 504 error response is returned to the UI with suggested query simplifications.

---

## 14. Non-Functional Requirements & Evaluation Plan

### 14.1 Non-Functional Requirements
- **Latency**: End-to-end analytical query response time $\le 2.5$ seconds (LLM planning + in-memory DuckDB tool calls + composition).
- **Concurrency**: DuckDB connection lock handles $\ge 15$ concurrent user queries without locking contention or data corruption.
- **Observability**: Every query turn logs prompt tokens, completion tokens, DuckDB query latency, tool execution traces, and evidence IDs in PostgreSQL `query_history`.

### 14.2 Test & Evaluation Plan: 15 Core NL Questions

| # | User Natural Language Question | Expected Primary Tool Calls | Expected Result Shape |
|:---:|:---|:---|:---|
| 1 | "Why did our spend increase last quarter?" | `get_pvm_decomposition` | PVM Waterfall + Price/Volume Drivers |
| 2 | "Show our top suppliers and tail spend breakdown." | `get_pareto_abc`, `get_tail_spend` | ABC Pareto Chart + Tail Vendor Count |
| 3 | "Where are we paying different prices for the same item?" | `get_price_dispersion` | CV Table + Price Harmonization Cards |
| 4 | "Are there any duplicate payments or invoices?" | `get_duplicate_candidates` | Duplicate Risk Table + Recovery Potential |
| 5 | "How much spend is off-contract in IT Hardware?" | `get_contract_leakage` | Leakage % + Shift-to-Contract Card |
| 6 | "Show spending trends across all business units." | `get_spend_overview` | Multi-line time series by Business Unit |
| 7 | "Did we have any split POs circumventing approvals?" | `get_split_po_anomalies` | Clustered PO table grouped by vendor |
| 8 | "What are the top 3 savings opportunities right now?" | `get_price_dispersion`, `get_contract_leakage`, `get_tail_spend` | Prioritized Action Cards (LEV-01, 02, 03) |
| 9 | "How can we optimize our payment terms to free up cash?"| `get_spend_overview` (with terms) | Working Capital Benefit Table (LEV-04) |
| 10 | "Now filter that last analysis to only North America." | Contextual drill-down on previous tool | Updated PVM/Pareto with regional filter |
| 11 | "Which categories had the highest inflation impact?" | `get_pvm_decomposition` (grouped) | Category ranking by Price Effect $\Delta P$ |
| 12 | "Show me all transactions for item IT-MEM-001." | `get_preview` (filtered) | Line-item transactional table |
| 13 | "What is our spend under contract trajectory?" | `get_spend_overview` (monthly) | Time-series contract compliance % |
| 14 | "How fragmented is our packaging supplier base?" | `get_pareto_abc`, `get_tail_spend` | Consolidation opportunity card |
| 15 | "What happens if we accept the top two price levers?" | `procurement_actions` aggregation | Recalculated savings funnel totals |

---

## 15. Phased Delivery Plan

### Phase 1: Canonical Spend Schema, Conversational Storage & Core Analytical Tools (Sprints 1–2)
- **Scope**: Canonical schema auto-mapping, user confirmation modal, DuckDB capability detector, `conversations` database schema, core DuckDB spend tools (`get_spend_overview`, `get_pareto_abc`, `get_tail_spend`).
- **Exit Criteria**: Datasets upload with verified column roles; multi-turn conversations persist in PostgreSQL; basic descriptive tool execution operates through DuckDB.
- **Effort**: Medium (**M**).

### Phase 2: Diagnostic & Prescriptive Tools, Staged LLM DeepAgent & SSE Streaming (Sprints 3–4)
- **Scope**: Diagnostic DuckDB tools (`get_pvm_decomposition`, `get_price_dispersion`, `get_duplicate_candidates`), `LeverPlaybook` rule engine, staged `deep_agent.py` pipeline (Planner $\rightarrow$ Tools $\rightarrow$ Validator $\rightarrow$ Composer), self-healing retry loop, SSE streaming endpoint (`/api/analysis/query/stream`), live pipeline activity stepper, 3-layer frontend layout.
- **Exit Criteria**: Natural language queries stream live execution stages to the UI in real time, answering "Why spend changed" with mathematically balanced PVM waterfalls and actionable lever cards via the LLM agent.
- **Effort**: Extra Large (**XL**).

### Phase 3: Conversational Memory, Action Tracking & Line-Item Drill-Down (Sprints 5–6)
- **Scope**: Multi-turn conversation drill-downs, action status tracking (Accept / Dismiss / Realize), savings realization funnel, raw transaction drill-through modal, audit PDF report export.
- **Exit Criteria**: Category managers can manage their savings pipeline collaboratively across sessions with full line-item auditability.
- **Effort**: Medium (**M**).

---

## 16. Appendix: Glossary of Procurement Terms & Formulas

- **PVM (Price-Volume-Mix)**: Standard financial framework separating cost movement into unit price changes, consumption quantity changes, and product specification shifts.
- **VWAP (Volume-Weighted Average Price)**:
  $$\text{VWAP} = \frac{\sum (P_i \times Q_i)}{\sum Q_i}$$
- **Price Dispersion & CV (Coefficient of Variation)**:
  $$\text{CV} = \left( \frac{\sigma_{\text{price}}}{\mu_{\text{price}}} \right) \times 100\%$$
- **Tail Spend**: The large volume of unmanaged low-dollar purchases (typically bottom 20% of spend across 80% of vendors).
- **Contract Leakage**: Purchases made with approved vendors outside the negotiated contract rates or catalogs.
- **Working Capital Benefit (Payment Terms)**:
  $$\text{Cash Freed} = \text{Annual Spend} \times \left( \frac{\text{New Terms Days} - \text{Old Terms Days}}{365} \right) \times \text{WACC}$$
- **Realization Factor ($R_f$)**: Discount rate applied to theoretical addressable savings to reflect negotiation slippage, implementation delay, and compliance attrition.
