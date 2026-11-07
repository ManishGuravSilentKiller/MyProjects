import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.dataset import Dataset, Conversation, ConversationMessage
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationFilterUpdateRequest,
    ConversationResponse,
    ConversationMessageResponse
)

router = APIRouter(prefix="/conversations", tags=["Conversational Context & Sessions"])


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new conversation session for a dataset"
)
async def create_conversation(
    req: ConversationCreateRequest,
    db: AsyncSession = Depends(get_db)
):
    ds = await db.execute(select(Dataset).where(Dataset.id == req.dataset_id))
    if not ds.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Dataset not found")

    conv_id = str(uuid.uuid4())
    conv = Conversation(
        id=conv_id,
        dataset_id=req.dataset_id,
        title=req.title or "Procurement Spend Session",
        active_filters={}
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)

    return ConversationResponse(
        id=conv.id,
        dataset_id=conv.dataset_id,
        title=conv.title,
        active_filters=conv.active_filters or {},
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[]
    )


@router.get(
    "/dataset/{dataset_id}",
    response_model=List[ConversationResponse],
    summary="List all conversations for a dataset"
)
async def list_dataset_conversations(
    dataset_id: str,
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Conversation)
        .where(Conversation.dataset_id == dataset_id)
        .order_by(Conversation.updated_at.desc())
    )
    convs = res.scalars().all()
    return [
        ConversationResponse(
            id=c.id,
            dataset_id=c.dataset_id,
            title=c.title,
            active_filters=c.active_filters or {},
            created_at=c.created_at,
            updated_at=c.updated_at,
            messages=[]
        )
        for c in convs
    ]


@router.get(
    "/{conversation_id}",
    response_model=ConversationResponse,
    summary="Get conversation session with all turn messages"
)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    c_res = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conv = c_res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation session not found")

    m_res = await db.execute(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    messages = m_res.scalars().all()

    return ConversationResponse(
        id=conv.id,
        dataset_id=conv.dataset_id,
        title=conv.title,
        active_filters=conv.active_filters or {},
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[
            ConversationMessageResponse(
                id=m.id,
                conversation_id=m.conversation_id,
                query_id=m.query_id,
                role=m.role,
                content=m.content,
                evidence_payload=m.evidence_payload or {},
                created_at=m.created_at
            )
            for m in messages
        ]
    )


@router.put(
    "/{conversation_id}/filters",
    response_model=ConversationResponse,
    summary="Update active filters for conversation session"
)
async def update_conversation_filters(
    conversation_id: str,
    req: ConversationFilterUpdateRequest,
    db: AsyncSession = Depends(get_db)
):
    c_res = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conv = c_res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation session not found")

    conv.active_filters = req.active_filters
    await db.commit()
    await db.refresh(conv)

    return ConversationResponse(
        id=conv.id,
        dataset_id=conv.dataset_id,
        title=conv.title,
        active_filters=conv.active_filters or {},
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[]
    )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete conversation session"
)
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    c_res = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conv = c_res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation session not found")

    await db.delete(conv)
    await db.commit()
