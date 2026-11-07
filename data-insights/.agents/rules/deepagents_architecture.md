---
description: Architecture Guidelines for LangChain DeepAgents and DuckDB OLAP Execution
always_on: true
---

# DeepAgents & DuckDB Architecture Rule

All AI analytical reasoning in `data-insights` must adhere to these standards:
1. **LangChain DeepAgents**:
   - Construct agents using `deepagents` with typed tool definitions.
   - Separate planning from execution: Agent first inspects the schema and plans the query, then generates analytical SQL, executes it, and formats the output.
2. **DuckDB Isolation**:
   - DuckDB must query Parquet files directly using `read_parquet('...')`.
   - Never allow arbitrary `os` or `subprocess` calls in tools. DuckDB SQL execution must be strictly read-only (`SELECT`, `WITH`, aggregations, window functions).
3. **Self-Healing Error Correction**:
   - If DuckDB returns an error (e.g. `BinderException` or unknown column), catch the traceback and route it back to the agent with the schema reminder to re-generate the corrected query (up to 3 attempts).
4. **Declarative Output Specs**:
   - The agent must output clean JSON with:
     - `explanation`: string (business-level insights)
     - `sql_query`: string (transparent audit trail)
     - `chart_spec`: object (valid Apache ECharts options schema)
     - `kpis`: array of key metric objects
