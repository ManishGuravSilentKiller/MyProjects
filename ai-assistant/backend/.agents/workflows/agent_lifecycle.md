# Coding Agent Execution Lifecycle Workflow

## Workflow Overview
This workflow defines the mandatory step-by-step lifecycle for coding agents implementing features or refactoring code in `ai-assistant`:

```mermaid
graph TD
    A[User Request] --> B[1. Specification Generation]
    B --> C[2. Clarification & Ambiguity Check]
    C --> D[3. Planning & Task Breakdown]
    D --> E[4. TDD Red-Green-Refactor]
    E --> F[5. Post-Implementation Review Validation]
    F -->|Validation Failed| E
    F -->|Validation Passed| G[6. Graphify Knowledge Sync]
    G --> H[Feature Completed]
```

## Step Guidelines

### Step 1: Feature Specification
Write a markdown specification in `backend/specs/feature_<name>_spec.md` defining API signatures, data schemas, requirements, and edge cases.

### Step 2: Clarification Phase
Check specifications against user requirements. Resolve underspecified parameters or ambiguities.

### Step 3: Implementation Planning
Create or update `implementation_plan.md` in Planning Mode detailing files to be added/modified and verification steps.

### Step 4: TDD Execution
- **Red**: Create `tests/test_<feature>.py` and run `uv run pytest` to confirm failure.
- **Green**: Write clean code in repositories, services, and routers until tests pass.
- **Refactor**: Optimize code, enforce Pydantic v2 schemas and type annotations.

### Step 5: Post-Implementation Review & Validation Loop
- Log any DDL schema changes in `backend/scripts/schema.sql`.
- Run full test suite (`uv run pytest`) and frontend build (`npm run build`).
- Perform code quality inspection. If any test or quality check fails, re-enter Step 4.

### Step 6: Graphify Sync & Completion
- Run `uv run graphify extract ../ --code-only` and `uv run graphify tree ../ --graph ../graphify-out/graph.json`.
- Update `walkthrough.md` with verification results.
