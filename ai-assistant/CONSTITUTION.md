# AI Assistant Platform - Project Constitution & Engineering Principles

> **Status**: Mandatory & Active  
> **Target Audience**: Human Developers & AI Coding Agents  
> **Scope**: All Full-Stack Code (Backend Python & Frontend React) under `ai-assistant/`

---

## Article I: Full-Stack Test-Driven Development (TDD) Mandate

All feature implementations, UI updates, bug fixes, refactoring, and API modifications **MUST** strictly adhere to the Red-Green-Refactor cycle across **BOTH Backend (BE) and Frontend (FE)**.

---

## Article II: Enterprise Application Architecture & Specification Standards

Every feature across the full stack must be specified in advance and adhere to enterprise design standards:
- **Backend Specs**: [`ai-assistant/backend/specs/feature_<name>_spec.md`](file:///c:/My_Folder/Programming/MyProjects/ai-assistant/backend/specs/)
- **Frontend Specs**: [`ai-assistant/frontend/specs/feature_<name>_ui_spec.md`](file:///c:/My_Folder/Programming/MyProjects/ai-assistant/frontend/specs/)

---

## Article III: Master Database Schema Logging Mandate

Every PostgreSQL schema modification, new table creation, or column migration **MUST** be explicitly logged in the project's master SQL schema script file:
- **Master DDL Script**: [`ai-assistant/backend/scripts/schema.sql`](file:///c:/My_Folder/Programming/MyProjects/ai-assistant/backend/scripts/schema.sql)

---

## Article IV: 6-Stage Full-Stack Agent Execution Lifecycle

```
 ┌─────────────────────────────────────────────────────────────────┐
 │ 1. Specification Generation  (BE & FE Specs)                    │
 └────────────────────────────────┬────────────────────────────────┘
                                  │
 ┌────────────────────────────────▼────────────────────────────────┐
 │ 2. Clarification & Ambiguity Resolution                         │
 └────────────────────────────────┬────────────────────────────────┘
                                  │
 ┌────────────────────────────────▼────────────────────────────────┐
 │ 3. Planning & Task Creation  (implementation_plan.md)           │
 └────────────────────────────────┬────────────────────────────────┘
                                  │
 ┌────────────────────────────────▼────────────────────────────────┐
 │ 4. Full-Stack TDD Implementation  (BE Pytest & FE Vitest)      │
 └────────────────────────────────┬────────────────────────────────┘
                                  │
 ┌────────────────────────────────▼────────────────────────────────┐
 │ 5. Post-Implementation Review & Cross-Validation Loop           │
 └────────────────────────────────┬────────────────────────────────┘
                                  │   (If validation fails ───► Loop back to Stage 4)
 ┌────────────────────────────────▼────────────────────────────────┐
 │ 6. Completion Gate & Mandatory Run Report Generation            │
 └─────────────────────────────────────────────────────────────────┘
```

---

## Article V: Mandatory Post-Completion Test Execution & Run Report

Upon completing any feature request or code change, the agent **MUST** present a standardized **Full-Stack Test Execution & Run Report** in the final response to the user, containing:

### 1. Test Run Report Table
- **Backend Test Runner (`pytest`)**: Total tests passed/failed, execution time, and exit status.
- **Frontend Test Runner (`vitest`)**: Total component tests passed/failed, execution time, and exit status.
- **Production Build Validation**: `npm run build` and `uv sync` validation exit codes.

### 2. Graphify Knowledge Graph Sync Status
- Total extracted nodes, dependency edges, community count, and a direct link to [`GRAPH_TREE.html`](file:///c:/My_Folder/Programming/MyProjects/ai-assistant/graphify-out/GRAPH_TREE.html).

### 3. Schema & Specification References
- Links to updated `schema.sql` and corresponding feature specification documents.

---

## Article VI: Knowledge Graph & Agent State Synchronization (Graphify)

Whenever any code file (`.py`, `.jsx`, `.js`, `.json`, `.sql`) or specification is modified:
1. **Extract AST Graph**: Run `uv run graphify extract ../ --code-only` from `backend/`.
2. **Rebuild Visual Tree**: Run `uv run graphify tree ../ --graph ../graphify-out/graph.json` from `backend/`.

---

## Article VII: Agent Pre-Merge Checklist

Before any feature is declared complete:
- [ ] **Full-Stack Specs Authored**: BE spec in `backend/specs/` and FE spec in `frontend/specs/`.
- [ ] **Backend TDD Compliance**: `pytest` test suite passing (`uv run pytest`).
- [ ] **Frontend TDD Compliance**: `vitest` test suite passing (`npm test`).
- [ ] **Schema Script Logged**: `backend/scripts/schema.sql` updated.
- [ ] **Post-Completion Run Report Presented**: Full-stack test execution report included in final turn output.
- [ ] **Graphify State Synchronized**: `graph.json` and `GRAPH_TREE.html` updated.
