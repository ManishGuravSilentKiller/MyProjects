from typing import Literal
from pydantic import BaseModel, Field


class ChatMessageItem(BaseModel):
    role: Literal["user", "assistant", "system"] = Field(description="Message sender role")
    content: str = Field(description="Message text content")


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, description="User prompt or question to the agent")
    history: list[ChatMessageItem] = Field(default_factory=list, description="Ephemeral conversation history for current session")


class MemoryItem(BaseModel):
    id: str = Field(description="Unique document ID in MongoDB")
    user_id: str = Field(description="User owner ID")
    title: str = Field(default="", description="Memory title or topic")
    content: str = Field(description="Stored memory content")
    category: str = Field(default="general", description="Memory category")
    tags: list[str] = Field(default_factory=list, description="Categorization tags")
    created_at: str = Field(description="Creation ISO timestamp")
    score: float | None = Field(default=None, description="Vector similarity match score if retrieved")


class AgentMetrics(BaseModel):
    provider: str = Field(default="google_genai", description="LLM Provider name")
    model: str = Field(default="gemini-3.1-flash-lite", description="LLM Model name")
    prompt_tokens: int = Field(default=0, description="Input / prompt token count")
    completion_tokens: int = Field(default=0, description="Output / completion token count")
    total_tokens: int = Field(default=0, description="Total tokens consumed across turn")
    duration_ms: float = Field(default=0.0, description="Execution duration in milliseconds")


class AgentChatResponse(BaseModel):
    response: str = Field(description="Agent final response text")
    tool_calls: list[dict] = Field(default_factory=list, description="Tools triggered during turn")
    memories: list[MemoryItem] = Field(default_factory=list, description="Memories recalled during turn")
    metrics: AgentMetrics | None = Field(default=None, description="Execution and token usage metrics")


class MemoryListResponse(BaseModel):
    memories: list[MemoryItem] = Field(description="List of stored memories for the user")
    total: int = Field(description="Total memory count")
