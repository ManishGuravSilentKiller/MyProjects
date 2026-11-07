# Feature Specification: Qdrant Vector Database Integration & Setup

- **Feature Name**: `feature_vector_database_setup`
- **Target Component**: Backend DB Layer (`app/db/vector.py`), System Health (`app/api/health.py`), Infrastructure (`docker-compose.yml`), Configuration (`app/config.py`), Frontend Admin Console (`AIAssistantApp.jsx`)
- **Status**: Approved & Active
- **Related Constitution Articles**: Article I (TDD Mandate), Article II (Enterprise Specs), Article IV (6-Stage Lifecycle), Article V (Mandatory Run Report), Article VI (Graphify Sync)

---

## 1. Overview & Objectives

Integrate **Qdrant** as the primary high-performance Vector Database for the AI Assistant platform. 
This setup provides the foundational vector storage engine, async client connection pooling, intelligent in-memory fallback for unit testing and offline development, containerized Docker Compose orchestration, and comprehensive health monitoring.

---

## 2. Technical Requirements & Architectural Contracts

### 2.1 Configuration (`app/config.py`)
Add the following configuration parameters to `Settings`:
- `QDRANT_HOST`: str = `localhost` (or `qdrant` in Docker)
- `QDRANT_PORT`: int = `6333`
- `QDRANT_GRPC_PORT`: int = `6334`
- `QDRANT_URL`: str | None = None (e.g., `http://localhost:6333` or `http://qdrant:6333`)
- `QDRANT_API_KEY`: str | None = None

### 2.2 Vector Database Layer (`app/db/vector.py`)
- **Connection Management**: Provide `get_qdrant_client() -> AsyncQdrantClient` returning a singleton or pooled client.
- **Intelligent In-Memory / Test Fallback**: 
  - If `TESTING="1"` or `ENVIRONMENT="test"`, initialize `AsyncQdrantClient(":memory:")`.
  - If remote Qdrant connection is unavailable or degraded, gracefully support in-memory mode or report diagnostics.
- **Health Check Probe (`check_qdrant_health() -> dict`)**:
  - Connect to Qdrant, retrieve cluster/collection statistics, and verify API responsiveness.
  - Return standardized dictionary: `{"status": "healthy" | "unhealthy" | "degraded", "database": "Qdrant Vector DB", "details": ...}`.

### 2.3 Health API Update (`app/api/health.py`)
- Update `HealthResponse` model to include `qdrant: DatabaseStatus`.
- Update `GET /api/health` to concurrently evaluate PostgreSQL, MongoDB, and Qdrant health statuses.
- Overall system status reports `ok` when all storage engines are operational.

### 2.4 Infrastructure & Orchestration (`docker-compose.yml`)
- Add `qdrant` service using official `qdrant/qdrant:latest` image.
- Expose ports `6333:6333` (REST API & Web Dashboard) and `6334:6334` (gRPC).
- Mount persistent volume `qdrant_data:/qdrant/storage`.
- Configure healthcheck probe for Qdrant service.
- Connect `backend` service dependency to `qdrant` with `QDRANT_URL=http://qdrant:6333`.

### 2.5 Frontend Admin Console (`AIAssistantApp.jsx`)
- Render a dedicated **Qdrant Vector DB** diagnostic card in the Admin Console alongside PostgreSQL and MongoDB.
- Display live connection status, version/storage details, and direct access link to the built-in Qdrant Web Dashboard (`http://localhost:6333/dashboard`).

---

## 3. TDD Test Cases (`tests/test_vector_db.py`)

1. `test_qdrant_client_initialization`: Verify `AsyncQdrantClient` successfully initializes and connects.
2. `test_qdrant_in_memory_collection_and_points`: Verify collection creation, vector point upserting, and retrieval in test environment.
3. `test_qdrant_health_check_function`: Verify `check_qdrant_health()` returns valid structured status dictionary.
4. `test_api_health_includes_qdrant`: Verify `GET /api/health` response payload includes `qdrant` field with status `healthy` or `operational`.
