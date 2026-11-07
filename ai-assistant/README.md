# AI Assistant Project

An enterprise-ready AI Assistant platform featuring a high-performance Python FastAPI backend (managed with `uv`), a responsive React UI frontend, PostgreSQL for metadata storage, MongoDB for document storage, Qdrant for vector storage & semantic search, and full containerization via Docker Compose.

> 📜 **Project Governance**: All development in this repository strictly adheres to the [Project Constitution](CONSTITUTION.md) (TDD Mandate, Enterprise SOLID Architecture, & Automated Graphify Knowledge Sync).


---

## Technical Stack

- **Backend API**: Python 3.12+, FastAPI, Pydantic v2, Swagger OpenAPI (`/docs`), SQLAlchemy & `asyncpg` (PostgreSQL), `motor` (MongoDB async), `qdrant-client` (Qdrant Vector DB).
- **Package & Environment Manager**: `uv` (Astral).
- **Frontend UI**: React 18, Vite, Lucide Icons, Vanilla CSS Design System.
- **Metadata Database**: PostgreSQL 17 (Latest stable).
- **Document Store Database**: MongoDB 8.0 (Latest stable).
- **Vector Database**: Qdrant (High-performance vector store with embedded in-memory fallback & web dashboard).
- **Codebase Knowledge Graph & Visualization**: Graphify (`graphifyy` AST static parser & D3 visual tree).
- **Orchestration**: Docker & Docker Compose.

---

## Codebase Dependency & Knowledge Graph (Graphify)

Graphify provides a interactive visual dependency graph and queryable knowledge graph for AI coding agents.

### View Interactive Project Graph
Open [`GRAPH_TREE.html`](file:///c:/My_Folder/Programming/MyProjects/ai-assistant/graphify-out/GRAPH_TREE.html) in your browser to view the interactive D3 dependency tree:
- **Location**: `ai-assistant/graphify-out/GRAPH_TREE.html`
- **Graph Metadata**: `ai-assistant/graphify-out/graph.json` (57 nodes, 60 dependency edges)

### Refreshing the Codebase Graph
Whenever new modules, routes, or components are added, run:
```bash
cd backend
uv run graphify extract ../ --code-only
uv run graphify tree ../ --graph ../graphify-out/graph.json
```


## Directory Structure

```
ai-assistant/
├── backend/                  # Python API Service (uv)
│   ├── app/                  # Application code
│   │   ├── api/              # Route endpoints & Swagger documentation
│   │   ├── db/               # PostgreSQL & MongoDB connection handlers
│   │   ├── config.py         # Pydantic environment configuration
│   │   └── main.py           # FastAPI entrypoint & OpenAPI specs
│   ├── pyproject.toml        # Dependencies configured for `uv`
│   └── Dockerfile            # Container build using ghcr.io/astral-sh/uv
├── frontend/                 # React UI Application
│   ├── src/                  # React components and styling
│   ├── vite.config.js        # Vite bundler & backend proxy config
│   ├── nginx.conf            # Nginx config for production container
│   └── Dockerfile            # Multi-stage Node + Nginx build
├── docker-compose.yml        # Orchestration for all services
└── .env.example              # Environment variables template
```

---

## Quickstart

### 1. Run Everything with Docker Compose

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Build and launch all containerized services:
   ```bash
   docker compose up -d --build
   ```
3. Access services:
   - **React Frontend**: [http://localhost:3000](http://localhost:3000)
   - **FastAPI Backend API**: [http://localhost:8000](http://localhost:8000)
   - **Swagger API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
   - **ReDoc API Specs**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
   - **Qdrant Vector Dashboard**: [http://localhost:6333/dashboard](http://localhost:6333/dashboard)

---

### 2. Local Development (Without Docker)

#### Backend Setup (`uv`)
```bash
cd backend

# Install dependencies using uv
uv sync

# Run backend API server
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup (`npm`)
```bash
cd frontend

# Install UI dependencies
npm install

# Run dev server
npm run dev
```
