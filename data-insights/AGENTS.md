# AI Agent Guidelines & Development Workflows

Welcome, AI Coding Agent. You are operating inside the **`data-insights`** standalone project.
All your actions in this repository are strictly governed by [CONSTITUTION.md](CONSTITUTION.md).

---

## 1. Spec-First & TDD Mandate
Before writing any implementation code:
1. **Author the Feature Specs**:
   - Backend spec: `backend/specs/feature_<name>_spec.md`
   - Frontend spec: `frontend/specs/feature_<name>_ui_spec.md`
   - Update architecture docs in `README.md` if module interfaces change.
2. **Execute RED Phase (Tests First)**:
   - Backend: Write tests in `backend/tests/` and run `uv run pytest` to verify failure.
   - Frontend: Write tests in `frontend/src/**/__tests__/` and run `npm test` to verify failure.
3. **Execute GREEN Phase (Minimal Code)**:
   - Implement backend services, DuckDB engine, deepagents workflows, and React TSX components.
   - Run tests until 100% pass.
4. **Execute REFACTOR & Graphify Sync**:
   - Run graphify extraction to sync the project knowledge graph and link module edges.

---

## 2. LLM Reasoning Pattern: LangChain DeepAgents
- Use `deepagents` for structuring analytical agents.
- Always provide clear tools:
  - `inspect_dataset_schema`: Extracts columns, types, sample values, null counts.
  - `execute_duckdb_sql`: Runs safe read-only SQL against parquet files.
  - `generate_echarts_spec`: Produces valid ECharts JSON specs.
  - `summarize_insights`: Generates business-level findings and KPI cards.
- Implement self-healing loops for SQL execution tracebacks.

---

## 3. Knowledge Graph Maintenance (Graphify)
Run these commands from `data-insights/` whenever new symbols or files are introduced:
```powershell
uvx --from graphifyy graphify extract . --code-only
uvx --from graphifyy graphify tree --graph graphify-out/graph.json --output graphify-out/GRAPH_TREE.html
```
Ensure `graphify-out/GRAPH_TREE.html` is updated.

---

## 4. Continuous Container Build & Verification
Whenever any feature implementation or code change is completed and tests pass:
1. Rebuild and launch the full container stack:
   ```powershell
   docker compose up -d --build
   ```
2. Verify all 3 containers are healthy via `docker ps` and `curl http://localhost:8000/api/health`.

