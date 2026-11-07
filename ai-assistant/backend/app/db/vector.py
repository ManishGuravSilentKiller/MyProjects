import os
from qdrant_client import AsyncQdrantClient
from app.config import settings

_qdrant_client: AsyncQdrantClient | None = None


def get_qdrant_client() -> AsyncQdrantClient:
    """Provide a singleton or pooled AsyncQdrantClient instance.
    
    If running in a test environment (TESTING=1 or ENVIRONMENT=test),
    an in-memory embedded Qdrant instance (":memory:") is returned.
    Otherwise, connects to the configured QDRANT_URL.
    """
    global _qdrant_client
    if _qdrant_client is None:
        is_testing = os.getenv("TESTING", "0") == "1" or settings.ENVIRONMENT == "test"
        if is_testing:
            _qdrant_client = AsyncQdrantClient(":memory:")
        else:
            _qdrant_client = AsyncQdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY,
                timeout=10.0
            )
    return _qdrant_client


async def reset_qdrant_client():
    """Close and reset active Qdrant client instance (useful for test isolations)"""
    global _qdrant_client
    if _qdrant_client is not None:
        try:
            await _qdrant_client.close()
        except Exception:
            pass
        _qdrant_client = None


async def check_qdrant_health() -> dict:
    """Check connection status and telemetry for Qdrant Vector Database"""
    try:
        client = get_qdrant_client()
        collections_response = await client.get_collections()
        collection_count = len(collections_response.collections)
        
        is_memory = os.getenv("TESTING", "0") == "1" or settings.ENVIRONMENT == "test"
        mode_desc = "Embedded In-Memory Mode" if is_memory else f"Connected to {settings.QDRANT_URL}"

        return {
            "status": "healthy",
            "database": "Qdrant Vector DB",
            "details": f"Qdrant Active ({collection_count} collections, {mode_desc})"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "Qdrant Vector DB",
            "error": str(e)
        }
