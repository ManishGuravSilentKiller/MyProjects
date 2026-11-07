from fastapi import APIRouter, Depends, HTTPException, status
from app.api.auth import get_authenticated_user_id
from app.schemas.agent import AgentChatRequest, AgentChatResponse, MemoryListResponse, MemoryItem
from app.services.memory_service import MemoryService
from app.services.agent_service import run_agent_turn

router = APIRouter(prefix="/agent", tags=["AI Deep Agent & Conversational Memory"])
memory_service = MemoryService()


@router.post(
    "/chat",
    response_model=AgentChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Chat with LangChain Gemini Deep Agent",
    description="Processes user message with ephemeral in-memory conversation context and tools to remember/recall key info from Qdrant and MongoDB."
)
async def chat_with_agent(
    req: AgentChatRequest,
    user_id: str = Depends(get_authenticated_user_id)
):
    history_dicts = [h.model_dump() for h in req.history]
    result = await run_agent_turn(
        user_id=user_id,
        message=req.message,
        history=history_dicts,
        memory_service=memory_service
    )

    mem_items = [
        MemoryItem(
            id=m["id"],
            user_id=m["user_id"],
            title=m.get("title", ""),
            content=m.get("content", ""),
            category=m.get("category", "general"),
            tags=m.get("tags", []),
            created_at=m.get("created_at", ""),
            score=m.get("score")
        )
        for m in result.get("memories", [])
    ]

    return AgentChatResponse(
        response=result["response"],
        tool_calls=result.get("tool_calls", []),
        memories=mem_items,
        metrics=result.get("metrics")
    )


@router.get(
    "/memories",
    response_model=MemoryListResponse,
    status_code=status.HTTP_200_OK,
    summary="List Stored User Memories",
    description="Retrieves all permanent key information and notes stored in MongoDB & Qdrant for the authenticated user."
)
async def list_user_memories(
    user_id: str = Depends(get_authenticated_user_id)
):
    memories = await memory_service.list_memories(user_id=user_id)
    items = [
        MemoryItem(
            id=m["id"],
            user_id=m["user_id"],
            title=m.get("title", ""),
            content=m.get("content", ""),
            category=m.get("category", "general"),
            tags=m.get("tags", []),
            created_at=m.get("created_at", "")
        )
        for m in memories
    ]
    return MemoryListResponse(memories=items, total=len(items))


@router.delete(
    "/memories/{memory_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete User Memory",
    description="Deletes a specific stored memory from MongoDB document store and Qdrant vector database."
)
async def delete_user_memory(
    memory_id: str,
    user_id: str = Depends(get_authenticated_user_id)
):
    deleted = await memory_service.delete_memory(user_id=user_id, memory_id=memory_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found or does not belong to user."
        )
    return {"status": "success", "message": f"Memory {memory_id} deleted."}
