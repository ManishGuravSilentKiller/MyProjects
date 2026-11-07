import os
os.environ["TESTING"] = "1"

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.db.postgres import init_db
from app.core.security import create_access_token
from app.db.vector import reset_qdrant_client
from app.services.memory_service import MemoryService
from app.services.agent_service import build_agent_tools, run_agent_turn


@pytest.fixture(autouse=True)
async def cleanup():
    await reset_qdrant_client()
    yield
    await reset_qdrant_client()


@pytest.mark.asyncio
async def test_agent_tools_execution():
    """Verify remember_user_info, recall_user_info, and forget_user_info tools operate correctly"""
    user_id = "test-agent-user"
    memory_service = MemoryService()
    tools = build_agent_tools(user_id=user_id, memory_service=memory_service)

    tool_dict = {t.name: t for t in tools}
    assert "remember_user_info" in tool_dict
    assert "recall_user_info" in tool_dict
    assert "list_stored_user_info" in tool_dict
    assert "forget_user_info" in tool_dict

    # 1. Execute remember_user_info tool
    remember_tool = tool_dict["remember_user_info"]
    save_result = await remember_tool.ainvoke({"info": "My favorite programming language is Python 3.12."})
    assert "Saved" in save_result or "remembered" in save_result.lower()

    # 2. Execute recall_user_info tool
    recall_tool = tool_dict["recall_user_info"]
    recall_result = await recall_tool.ainvoke({"query": "favorite programming language"})
    assert "Python" in recall_result

    # 3. Execute forget_user_info tool
    forget_tool = tool_dict["forget_user_info"]
    forget_result = await forget_tool.ainvoke({"query": "favorite programming language"})
    assert "deleted" in forget_result.lower() or "forgot" in forget_result.lower()


@pytest.mark.asyncio
async def test_api_agent_chat_endpoint_with_auth_and_metrics():
    """Verify POST /api/agent/chat requires auth, processes prompt, and returns assistant response with token metrics"""
    await init_db()
    token = create_access_token(user_id="user-12345", email="testagent@example.com")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Unauthenticated request should fail with 401
        unauth_res = await ac.post("/api/agent/chat", json={"message": "Hello!"})
        assert unauth_res.status_code == 401

        # 2. Authenticated chat turn
        auth_res = await ac.post(
            "/api/agent/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": "Remember that my mother's birthday is on October 25th.",
                "history": []
            }
        )
        assert auth_res.status_code == 200, auth_res.text
        data = auth_res.json()
        assert "response" in data
        assert isinstance(data["response"], str)
        assert len(data["response"]) > 0
        assert "metrics" in data
        assert data["metrics"] is not None
        assert "total_tokens" in data["metrics"]
        assert data["metrics"]["total_tokens"] > 0
        assert "duration_ms" in data["metrics"]

        # 3. Query the remembered info
        recall_res = await ac.post(
            "/api/agent/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": "When is my mother's birthday?",
                "history": [
                    {"role": "user", "content": "Remember that my mother's birthday is on October 25th."},
                    {"role": "assistant", "content": data["response"]}
                ]
            }
        )
        assert recall_res.status_code == 200
        recall_data = recall_res.json()
        assert "response" in recall_data
        assert "October" in recall_data["response"] or "25" in recall_data["response"]
        assert recall_data["metrics"]["duration_ms"] >= 0

        # 4. Forget the info via agent
        forget_res = await ac.post(
            "/api/agent/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "message": "Please forget my mother's birthday.",
                "history": []
            }
        )
        assert forget_res.status_code == 200
        forget_data = forget_res.json()
        assert "response" in forget_data
        assert "deleted" in forget_data["response"].lower() or "forgot" in forget_data["response"].lower()
