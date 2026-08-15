# Mandatory Agent Execution Constitution & Run Report Rules

Every AI Agent working on `ai-assistant` MUST strictly observe the following rules:

1. **Mandatory Post-Completion Test Execution & Run Report**:
   - Upon completing any feature, ALWAYS display a Full-Stack Test Run Report table in your final turn output detailing pytest results, vitest results, build verification status, and Graphify sync metrics.

2. **Full-Stack Test-Driven Development (TDD)**:
   - Backend `pytest` and Frontend `vitest` tests MUST be written and verified failing before implementing feature code.

3. **PostgreSQL Schema Logging Mandate**:
   - Any database table or model change MUST be logged in `backend/scripts/schema.sql`.

4. **Automatic Graphify Sync**:
   - After completing file edits, IMMEDIATELY run:
     `uv run graphify extract ../ --code-only`
     `uv run graphify tree ../ --graph ../graphify-out/graph.json`
   - Ensure `graphify-out/graph.json` and `graphify-out/GRAPH_TREE.html` are updated before concluding work.
