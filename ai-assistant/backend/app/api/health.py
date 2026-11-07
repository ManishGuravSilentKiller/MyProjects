from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.db.postgres import check_postgres_health
from app.db.mongo import check_mongo_health
from app.db.vector import check_qdrant_health

router = APIRouter(prefix="/health", tags=["System Health & Status"])


class DatabaseStatus(BaseModel):
    status: str = Field(description="Connection health status (healthy/unhealthy)")
    database: str = Field(description="Database engine name")
    details: str | None = Field(default=None, description="Database version info or diagnostic details")
    error: str | None = Field(default=None, description="Error message if unhealthy")


class HealthResponse(BaseModel):
    status: str = Field(description="Overall system status (ok/degraded)")
    environment: str = Field(description="Execution environment")
    postgres: DatabaseStatus = Field(description="PostgreSQL metadata store health status")
    mongodb: DatabaseStatus = Field(description="MongoDB document store health status")
    qdrant: DatabaseStatus = Field(description="Qdrant vector database health status")


@router.get(
    "",
    response_model=HealthResponse,
    summary="Check Backend & Database Health",
    description="Returns system operational status along with live connection checks for PostgreSQL 17 (metadata store), MongoDB 8.0 (document store), and Qdrant (vector store)."
)
async def get_health_status():
    postgres_status = await check_postgres_health()
    mongo_status = await check_mongo_health()
    qdrant_status = await check_qdrant_health()

    overall_ok = (
        postgres_status.get("status") == "healthy" and
        mongo_status.get("status") == "healthy" and
        qdrant_status.get("status") == "healthy"
    )

    return HealthResponse(
        status="ok" if overall_ok else "degraded",
        environment="development",
        postgres=DatabaseStatus(**postgres_status),
        mongodb=DatabaseStatus(**mongo_status),
        qdrant=DatabaseStatus(**qdrant_status)
    )
