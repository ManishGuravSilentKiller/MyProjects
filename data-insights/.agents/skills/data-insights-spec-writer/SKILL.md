---
name: data-insights-spec-writer
description: Use when authoring feature specifications, module architecture documents, and test plans for the data-insights platform before writing implementation code.
---

# Feature Specification & Architecture Writer Skill

This skill guides the authoring of comprehensive feature specifications adhering to [CONSTITUTION.md](../../CONSTITUTION.md).

## Specification Structure

When drafting a new feature, generate both Backend and Frontend specifications:

### 1. Backend Spec (`backend/specs/feature_<name>_spec.md`)
- **Feature Name & Overview**: Business problem and user outcome.
- **API Endpoints**: Method, route, query params, request body schema, response schema.
- **DuckDB Analytical Logic**: Table queries, aggregations, data conversions.
- **DeepAgents Workflow**: Agent role, prompt additions, tools, retry/self-healing logic.
- **Database Schema (PostgreSQL)**: New tables or columns to be logged in `backend/scripts/schema.sql`.
- **Test Scenarios**: Specific unit and integration test assertions for `pytest`.

### 2. Frontend Spec (`frontend/specs/feature_<name>_ui_spec.md`)
- **Component Hierarchy & Layout**: Wireframe/visual structure, layout cards, responsive behavior.
- **TypeScript Interfaces**: Data models, chart options, state management.
- **Apache ECharts Specs**: Visualization types, axis bindings, color palettes, data zoom, tooltips.
- **TanStack Table Configurations**: Column definitions, sorting, filtering, pagination.
- **User Interactions**: Loading indicators, error banners, empty states.
- **Test Scenarios**: Component render and user interaction test cases for `vitest`.

### 3. Architecture & Module Documentation Sync
- Update `README.md` and module architecture diagrams whenever new services, stores, or UI components are introduced.
