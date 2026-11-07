# Project Guidelines & Autonomous Workflows

## Auto-Deploy Workflow
- Whenever any change or feature implementation is complete and all automated test suites have passed (`uv run pytest`), always rebuild and deploy the Docker services (`docker compose up -d --build`).
- Always check that all 5 containers (`frontend`, `backend`, `postgres`, `mongodb`, `qdrant`) are up and healthy via `docker ps` and `GET /api/health`.
