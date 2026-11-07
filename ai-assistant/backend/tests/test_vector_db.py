import os
os.environ["TESTING"] = "1"

import pytest
from httpx import AsyncClient, ASGITransport
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qmodels

from app.main import app
from app.db.postgres import init_db
from app.db.vector import get_qdrant_client, check_qdrant_health, reset_qdrant_client


@pytest.fixture(autouse=True)
async def cleanup_vector_client():
    await reset_qdrant_client()
    yield
    await reset_qdrant_client()


@pytest.mark.asyncio
async def test_qdrant_client_initialization_in_test_mode():
    """Verify that in test environment, get_qdrant_client returns an AsyncQdrantClient instance"""
    client = get_qdrant_client()
    assert isinstance(client, AsyncQdrantClient)
    collections = await client.get_collections()
    assert hasattr(collections, "collections")
    assert isinstance(collections.collections, list)


@pytest.mark.asyncio
async def test_qdrant_collection_creation_and_point_storage():
    """Verify creating a collection, upserting vector points, and querying them in Qdrant"""
    client = get_qdrant_client()
    collection_name = "test_semantic_docs"

    # Create collection with 4-dimensional vectors
    await client.create_collection(
        collection_name=collection_name,
        vectors_config=qmodels.VectorParams(size=4, distance=qmodels.Distance.COSINE),
    )

    # Verify collection exists
    exists = await client.collection_exists(collection_name=collection_name)
    assert exists is True

    # Upsert sample vector points with payload metadata
    points = [
        qmodels.PointStruct(
            id=1,
            vector=[0.1, 0.2, 0.3, 0.4],
            payload={"title": "Vector Databases Overview", "category": "architecture"}
        ),
        qmodels.PointStruct(
            id=2,
            vector=[0.9, 0.8, 0.7, 0.6],
            payload={"title": "FastAPI Async Routing", "category": "backend"}
        )
    ]
    await client.upsert(collection_name=collection_name, points=points)

    # Retrieve point by ID
    retrieved = await client.retrieve(collection_name=collection_name, ids=[1])
    assert len(retrieved) == 1
    assert retrieved[0].payload["title"] == "Vector Databases Overview"
    assert retrieved[0].payload["category"] == "architecture"

    # Perform nearest neighbor search
    search_result = await client.query_points(
        collection_name=collection_name,
        query=[0.1, 0.2, 0.3, 0.39],
        limit=1
    )
    assert len(search_result.points) >= 1
    assert search_result.points[0].id == 1


@pytest.mark.asyncio
async def test_check_qdrant_health():
    """Verify check_qdrant_health returns healthy status and engine details"""
    status = await check_qdrant_health()
    assert "status" in status
    assert status["database"] == "Qdrant Vector DB"
    assert status["status"] == "healthy"
    assert "details" in status


@pytest.mark.asyncio
async def test_api_health_endpoint_includes_qdrant():
    """Verify GET /api/health returns health status for postgres, mongodb, and qdrant"""
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert "status" in data
        assert "postgres" in data
        assert "mongodb" in data
        assert "qdrant" in data
        assert data["qdrant"]["database"] == "Qdrant Vector DB"
        assert data["qdrant"]["status"] in ["healthy", "operational"]
