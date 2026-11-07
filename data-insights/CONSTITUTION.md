# Data Insights Platform - Project Constitution & Engineering Principles

> **Status**: Mandatory & Active  
> **Target Audience**: Human Developers & AI Coding Agents  
> **Scope**: All Full-Stack Code (Backend Python & Frontend React/TypeScript) under `data-insights/`

---

## Article I: Spec-Driven Development Mandate

No code shall be written without an approved, finalized specification. Every feature, bug fix, or refactor must follow the **Spec-First Protocol**:
1. **Backend Specification**: Created in [`backend/specs/feature_<name>_spec.md`](backend/specs/)
   - Must specify: API Endpoints (Pydantic models, request/response JSON), DuckDB query patterns, DeepAgents prompt/tool definitions, PostgreSQL schema impacts, error handling, and test requirements.
2. **Frontend Specification**: Created in [`frontend/specs/feature_<name>_ui_spec.md`](frontend/specs/)
   - Must specify: UI layout, TypeScript interfaces, ECharts configuration schema, TanStack Table columns, user interaction flows, loading/error states, and Vitest component test scenarios.
3. **Architecture & Module Documentation**:
   - The overall architecture document in `README.md` and module docs must be updated concurrently whenever a new module or service is added or modified.

---

## Article II: Full-Stack Test-Driven Development (TDD) Lifecycle

All feature implementations **MUST** strictly follow the Red-Green-Refactor cycle:

```
┌────────────────────────────────────────────────────────┐
│ Stage 1: Specification Authoring & Sign-Off            │
│ (backend/specs/ & frontend/specs/)                     │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│ Stage 2: RED Phase (Write Failing Tests First)         │
│ • Backend: pytest unit & integration tests             │
│ • Frontend: vitest & react-testing-library tests       │
│ • Verify tests fail for expected reasons               │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│ Stage 3: GREEN Phase (Implement Minimal Code)          │
│ • Backend: FastAPI routes, DuckDB engine, DeepAgent    │
│ • Frontend: React TSX components, ECharts, TanStack    │
│ • Run tests until 100% pass                            │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│ Stage 4: REFACTOR Phase (Clean & Optimize)             │
│ • Ensure SOLID principles, async safety, type coverage │
│ • All tests remain green                               │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│ Stage 5: Knowledge Graph Sync (Graphify)               │
│ • Extract AST & rebuild D3 collapsible tree            │
│ • Verify module linkage integrity                      │
└────────────────────────────────────────────────────────┘
```

---

## Article III: Master Database Schema Logging Mandate

Every PostgreSQL schema modification, new table creation, index, or column change **MUST** be explicitly logged in the project's master SQL schema script:
- **Master DDL Script**: [`backend/scripts/schema.sql`](backend/scripts/schema.sql)
- Raw ad-hoc migrations without logging in `schema.sql` are strictly forbidden.

---

## Article IV: Architecture & Coding Principles

### 1. Backend Principles (Python + FastAPI + DuckDB)
- **Dependency Management**: Use `uv` exclusively. Lock dependencies with `uv.lock`.
- **In-Process Analytical Isolation**:
  - All dataset aggregations, filters, and analytical queries **MUST** execute via **DuckDB** against Parquet files.
  - Never load entire massive datasets into Python memory with unrestricted `eval()` or `exec()`.
  - DuckDB queries must run with read-only guarantees on uploaded files.
- **LLM Reasoning with LangChain DeepAgents**:
  - LLM agents must be structured using `deepagents` with well-defined tools (`inspect_schema`, `execute_sql`, `format_chart_spec`, `explain_insights`).
  - Implement self-healing: when SQL execution errors occur, catch the traceback, pass it back to the agent, and self-correct up to 3 retry iterations before failing gracefully.
- **Type Safety & Schemas**:
  - All API contracts must use Pydantic v2 schemas with explicit types, descriptions, and examples.
  - Asynchronous I/O must be used for database access (`asyncpg`, `SQLAlchemy async`).

### 2. Frontend Principles (React + TypeScript + Vite)
- **Strict TypeScript**:
  - No `any` types. Define explicit interfaces in `src/types/` for all API responses, DuckDB query outputs, and ECharts specifications.
- **Styling Architecture**:
  - Use Vanilla CSS design system with CSS custom properties (`--bg-primary`, `--accent`, `--glass-bg`).
  - Dark mode by default with glassmorphic cards, smooth micro-transitions, and responsive dashboard grids.
- **Visualization Quality**:
  - Use Apache ECharts (`echarts-for-react`) with declarative JSON specs.
  - Charts must support responsive resizing (`resize()`), interactive tooltips, data zooming, and theme synchronization.
- **Tabular Data Handling**:
  - Use TanStack Table v8 for dataset previews with client-side sorting, column filtering, and pagination.

---

## Article V: Knowledge Graph & Agent State Synchronization (Graphify)

Whenever any code file (`.py`, `.ts`, `.tsx`, `.sql`) or specification is added or modified:
1. **Extract AST Knowledge Graph**:
   ```bash
   uvx --from graphifyy graphify extract . --code-only
   ```
2. **Rebuild Interactive D3 Tree**:
   ```bash
   uvx --from graphifyy graphify tree --graph graphify-out/graph.json --output graphify-out/GRAPH_TREE.html
   ```
3. **Verify Edge Linkages**: Ensure new modules and components connect to the broader dependency graph without dangling references.

---

## Article VI: Continuous Container Build & Verification Mandate

Every time a feature is implemented, modified, or verified:
1. **Full-Stack Container Build & Launch**:
   - The agent MUST trigger container build and verification via:
     ```bash
     docker compose up -d --build
     ```
2. **Container Health & Connectivity Check**:
   - Verify all 3 services (`data_insights_postgres`, `data_insights_backend`, `data_insights_frontend`) are healthy:
     ```bash
     docker ps
     curl http://localhost:8000/api/health
     ```

---

## Article VII: Mandatory Pre-Merge & Completion Checklist

Before any feature or task is declared complete:
- [ ] **Specs Authored & Approved**: Backend spec in `backend/specs/` and Frontend spec in `frontend/specs/`.
- [ ] **Architecture Docs Updated**: Updated `README.md` and module documentation if new services or routes were introduced.
- [ ] **Backend TDD Passing**: `uv run pytest` passes 100%.
- [ ] **Frontend TDD Passing**: `npm test` (Vitest) passes 100%.
- [ ] **TypeScript Build Validated**: `npm run build` exits with code 0 (no type errors).
- [ ] **Docker Containers Verified**: `docker compose up -d --build` successful and all 3 services active.
- [ ] **Schema Script Logged**: `backend/scripts/schema.sql` reflects all database changes.
- [ ] **Graphify State Synchronized**: `graph.json` and `GRAPH_TREE.html` regenerated and linked.
- [ ] **Post-Completion Report Presented**: Standardized execution summary with test outputs included in final response.
