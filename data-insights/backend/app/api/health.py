import time
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.db.session import get_db
import duckdb

router = APIRouter(prefix="/health", tags=["Health & Status"])


@router.get("", summary="System Health & Diagnostic Check")
async def health_check(db: AsyncSession = Depends(get_db)):
    # Check DuckDB in-process engine
    duck_status = "healthy"
    try:
        duckdb.execute("SELECT 1;").fetchone()
    except Exception as e:
        duck_status = f"unhealthy: {str(e)}"

    # Check PostgreSQL connection
    pg_status = "healthy"
    try:
        await db.execute(text("SELECT 1;"))
    except Exception as e:
        pg_status = f"unhealthy/disconnected: {str(e)}"

    return {
        "status": "healthy" if "unhealthy" not in (duck_status + pg_status) else "degraded",
        "service": "data-insights-backend",
        "timestamp": time.time(),
        "components": {
            "duckdb_engine": duck_status,
            "postgresql_metadata": pg_status
        }
    }
