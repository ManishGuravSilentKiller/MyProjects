from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class ConversationCreateRequest(BaseModel):
    dataset_id: str
    title: Optional[str] = "Procurement Spend Session"


class ConversationFilterUpdateRequest(BaseModel):
    active_filters: Dict[str, Any] = Field(default_factory=dict)


class ConversationMessageResponse(BaseModel):
    id: str
    conversation_id: str
    query_id: Optional[str] = None
    role: str
    content: str
    evidence_payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[datetime] = None


class ConversationResponse(BaseModel):
    id: str
    dataset_id: str
    title: str
    active_filters: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    messages: List[ConversationMessageResponse] = Field(default_factory=list)
