# Data Insights Agent Platform

An enterprise-ready AI Data Analysis & Dashboarding Agent platform.
Features an in-process **DuckDB** OLAP analytical engine, **LangChain DeepAgents** for autonomous reasoning and self-healing Text-to-SQL/Python, a **FastAPI** Python backend (managed with `uv`), a **React 18/19 + TypeScript + Vite** frontend with **Apache ECharts** and **TanStack Table**, and **PostgreSQL 17** for persistent dataset & dashboard cataloging.

> 📜 **Project Governance**: All development in this repository strictly adheres to the [Project Constitution](CONSTITUTION.md) (Spec-Driven Development, Full-Stack TDD Mandate, DeepAgents Architecture, & Automated Graphify Knowledge Sync).

---

## Technical Stack

- **Agentic AI & Reasoning**: LangChain `deepagents`, `langchain-google-genai`, Google Gemini 2.0 / 2.5 (Flash / Pro).
- **In-Memory Analytical Engine**: DuckDB (`duckdb>=1.1.0`), PyArrow (`pyarrow>=17.0.0`), `openpyxl`.
- **Backend API**: Python 3.12+, FastAPI, Pydantic v2, Uvicorn, SQLAlchemy async + `asyncpg` (PostgreSQL).
- **Package & Environment Manager**: `uv` (Astral).
- **Frontend UI & Visualizations**: React, TypeScript, Vite, Apache ECharts (`echarts`, `echarts-for-react`), TanStack Table v8, Lucide React, Vanilla CSS Design System.
- **Relational Metadata Store**: PostgreSQL 17.
- **Codebase Knowledge Graph & Module Visualization**: Graphify (`graphifyy` AST parser & D3 visual tree).
- **Containerization**: Docker & Docker Compose.

---

## Codebase Dependency & Knowledge Graph (Graphify)

Graphify provides an interactive visual dependency graph and queryable knowledge graph for coding agents and engineers.

### View Interactive Project Graph
Open [`GRAPH_TREE.html`](file:///c:/My_Folder/Programming/MyProjects/data-insights/graphify-out/GRAPH_TREE.html) in your browser:
- **Location**: `data-insights/graphify-out/GRAPH_TREE.html`
- **Graph Metadata**: `data-insights/graphify-out/graph.json`

### Refreshing the Codebase Graph
Whenever new modules, routes, or components are added:
```bash
uvx --from graphifyy graphify extract . --code-only
uvx --from graphifyy graphify tree --graph graphify-out/graph.json --output graphify-out/GRAPH_TREE.html
```

---

## Directory Structure

```
data-insights/
├── CONSTITUTION.md           # Mandatory Spec-Driven TDD Constitution
├── AGENTS.md                 # Agent instructions & development workflows
├── .agents/
│   ├── rules/                # Active coding & deployment rules
│   └── skills/               # Reusable agent procedures (spec-writer, graphify-sync)
├── docker-compose.yml        # PostgreSQL 17 orchestration
├── .env.example              # Environment variables template
├── backend/                  # FastAPI & DuckDB API Service (uv)
│   ├── specs/                # Backend feature specifications
│   ├── scripts/schema.sql    # Master PostgreSQL DDL schema
│   ├── app/                  # Application code (api, agent, engine, models, schemas)
│   ├── tests/                # Pytest unit & integration test suite
│   └── pyproject.toml        # Dependencies configured for `uv`
├── frontend/                 # React + TypeScript + Vite Dashboard
│   ├── specs/                # Frontend UI feature specifications
│   ├── src/                  # React components, charts, and styling
│   ├── package.json          # Dependencies & scripts (ECharts, TanStack Table)
│   └── tsconfig.json         # TypeScript configuration
└── graphify-out/             # Knowledge graph & D3 visualization tree
```

---

## Quickstart

### 1. Unified Single-Command Launch (Docker Compose)
Launch all 3 containerized services (`frontend`, `backend`, `postgres`) with a single command:
```bash
cd data-insights
docker compose up -d --build
```
- **React Frontend**: [http://localhost:3001](http://localhost:3001)
- **FastAPI Backend API**: [http://localhost:8000](http://localhost:8000)
- **Swagger OpenAPI Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Specs**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### 2. Local Development (Without Docker)

#### A. Launch Database
```bash
cd data-insights
docker compose up -d postgres
```

#### B. Run Backend API (`uv`)
```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### C. Run Frontend UI (`npm`)
```bash
cd frontend
npm.cmd install
npm.cmd run dev
```
- Local Web Application: [http://localhost:5173](http://localhost:5173)
