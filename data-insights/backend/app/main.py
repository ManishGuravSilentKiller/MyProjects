import sys
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.health import router as health_router
from app.api.datasets import router as datasets_router
from app.api.analysis import router as analysis_router
from app.api.dashboards import router as dashboards_router
from app.api.conversations import router as conversations_router

# Configure root logger with stdout handler to ensure all agent & pipeline logs are visible in docker logs
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure storage paths exist on startup
    _ = settings.dataset_storage_path
    # Auto-apply database schema updates if running against live PostgreSQL
    try:
        from app.db.migrate import run_migrations
        await run_migrations()
    except Exception as e:
        import logging
        logging.getLogger("uvicorn.error").warning(f"Database auto-migration warning: {e}")
    yield


app = FastAPI(
    title="Data Insights Agent API",
    description="Enterprise AI Data Analysis & Dashboarding Agent backend powered by DuckDB and LangChain DeepAgents.",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(health_router, prefix="/api")
app.include_router(datasets_router, prefix="/api")
app.include_router(analysis_router, prefix="/api")
app.include_router(dashboards_router, prefix="/api")
app.include_router(conversations_router, prefix="/api")


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to Data Insights Agent API",
        "docs": "/docs",
        "health": "/api/health"
    }
