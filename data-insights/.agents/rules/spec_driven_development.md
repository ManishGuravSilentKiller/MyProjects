---
description: Enforce Spec-Driven Development and Full-Stack TDD Red-Green-Refactor Cycle
always_on: true
---

# Spec-Driven Development & TDD Rule

Before implementing any feature, bug fix, or refactor in `data-insights`:
1. **Spec First**: Always draft and review specifications in:
   - `backend/specs/feature_<name>_spec.md`
   - `frontend/specs/feature_<name>_ui_spec.md`
2. **Tests First (RED)**: Write unit and integration tests before writing implementation code.
   - Backend: `uv run pytest` (confirm tests fail first).
   - Frontend: `npm test` via Vitest (confirm tests fail first).
3. **Implementation (GREEN)**: Write only the code required to make tests pass.
4. **Refactor & Validate**: Clean up code adhering to SOLID and TypeScript strictness without breaking tests.
5. **Schema Script Logging**: If modifying database tables, update `backend/scripts/schema.sql`.
