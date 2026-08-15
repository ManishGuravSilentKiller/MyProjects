from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

mongo_client: AsyncIOMotorClient | None = None


def get_mongo_client() -> AsyncIOMotorClient:
    global mongo_client
    if mongo_client is None:
        mongo_client = AsyncIOMotorClient(settings.MONGO_URL)
    return mongo_client


async def check_mongo_health() -> dict:
    """Check connection status for MongoDB Document Storage (Mongo 8.0)"""
    try:
        client = get_mongo_client()
        res = await client.admin.command('ping')
        server_info = await client.server_info()
        version_str = server_info.get("version", "unknown")
        return {
            "status": "healthy" if res.get('ok') == 1.0 else "unhealthy",
            "database": "MongoDB",
            "details": f"MongoDB v{version_str}"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "MongoDB",
            "error": str(e)
        }
