import sys
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.agent import router as agent_router
from app.db.postgres import init_db

# Configure application-wide root logging to output directly to stdout
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Lifecycle startup: Initialize database tables
    try:
        await init_db()
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.warning(f"Database initialization exception (will retry on container start): {e}")
    yield


app = FastAPI(
    title="AI Assistant Backend API",
    description="""
## Enterprise AI Assistant API Service

Powered by **Python (managed with `uv`)**, **FastAPI**, **PostgreSQL 17** (Metadata storage), **MongoDB 8.0** (Document storage), and **Qdrant** (Vector storage).

### Features
* 👤 **User Authentication & Accounts** (`/api/auth/register`, `/api/auth/login`, `/api/auth/me`)
* 📊 **Swagger OpenAPI Interactive Docs** (`/docs`)
* 📚 **ReDoc Alternative Specs** (`/redoc`)
* 🐘 **PostgreSQL Metadata Storage**
* 🍃 **MongoDB Document Storage**
* 🎯 **Qdrant Vector Database & Semantic Storage**
""",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# CORS middleware for React UI communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(agent_router, prefix="/api")


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to AI Assistant API",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/health",
        "auth": "/api/auth/register"
    }
