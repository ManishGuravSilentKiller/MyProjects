import os
os.environ["TESTING"] = "1"

import pytest
from app.services.memory_service import MemoryService
from app.db.vector import reset_qdrant_client, get_qdrant_client


@pytest.fixture(autouse=True)
async def cleanup():
    await reset_qdrant_client()
    yield
    await reset_qdrant_client()


@pytest.mark.asyncio
async def test_store_and_recall_memory_two_tier():
    """Verify storing memory writes to MongoDB and Qdrant, and recall performs semantic match -> MongoDB lookup"""
    memory_service = MemoryService()

    user_id = "test-user-123"
    content = "My passport number is AB9876543 and it expires in December 2030."
    title = "Passport Information"
    category = "personal"

    # 1. Store memory
    stored = await memory_service.store_memory(
        user_id=user_id,
        content=content,
        title=title,
        category=category,
        tags=["passport", "travel"]
    )

    assert stored is not None
    assert "id" in stored
    assert stored["user_id"] == user_id
    assert stored["content"] == content
    assert stored["title"] == title

    # 2. Search memory semantically
    results = await memory_service.search_memories(
        user_id=user_id,
        query="What is my passport number?",
        top_k=2
    )

    assert len(results) >= 1
    best_match = results[0]
    assert best_match["id"] == stored["id"]
    assert best_match["content"] == content
    assert best_match["title"] == title
    assert "score" in best_match


@pytest.mark.asyncio
async def test_memory_user_isolation():
    """Verify that User A cannot retrieve or recall memories belonging to User B"""
    memory_service = MemoryService()

    user_a = "user-alice"
    user_b = "user-bob"

    # Alice stores secret
    await memory_service.store_memory(
        user_id=user_a,
        content="Alice secret code is 4321.",
        title="Secret Code"
    )

    # Bob searches for secret code
    bob_results = await memory_service.search_memories(
        user_id=user_b,
        query="What is the secret code?",
        top_k=5
    )
    assert len(bob_results) == 0

    # Alice searches for secret code
    alice_results = await memory_service.search_memories(
        user_id=user_a,
        query="What is the secret code?",
        top_k=5
    )
    assert len(alice_results) >= 1
    assert "4321" in alice_results[0]["content"]


@pytest.mark.asyncio
async def test_list_and_delete_memory():
    """Verify listing and deleting memories"""
    memory_service = MemoryService()
    user_id = "user-charlie"

    mem1 = await memory_service.store_memory(user_id=user_id, content="Meeting at 2pm on Monday")
    mem2 = await memory_service.store_memory(user_id=user_id, content="Dentist appointment on Friday")

    listed = await memory_service.list_memories(user_id=user_id)
    assert len(listed) >= 2

    # Delete mem1
    deleted = await memory_service.delete_memory(user_id=user_id, memory_id=mem1["id"])
    assert deleted is True

    # Search should no longer return mem1
    search_res = await memory_service.search_memories(user_id=user_id, query="When is my meeting?")
    assert not any(m["id"] == mem1["id"] for m in search_res)
