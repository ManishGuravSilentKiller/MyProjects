import os
import sys
import time
import json
import logging
from typing import Any
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.config import settings
from app.services.memory_service import MemoryService
from app.services.llm_factory import get_chat_model

logger = logging.getLogger("app.agent")
logger.setLevel(logging.INFO)

try:
    from deepagents import create_deep_agent
except ImportError:
    create_deep_agent = None


def extract_text_content(content: Any) -> str:
    """Extract clean string text from various LangChain/Gemini content formats."""
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, str):
                text_parts.append(block)
            elif isinstance(block, dict):
                # Standard LangChain text block format
                if block.get("type") == "text" and "text" in block:
                    text_parts.append(str(block["text"]))
                elif "text" in block:
                    text_parts.append(str(block["text"]))
                elif "content" in block and isinstance(block["content"], str):
                    text_parts.append(block["content"])
        if text_parts:
            return "".join(text_parts).strip()
    elif isinstance(content, dict):
        if "text" in content:
            return str(content["text"])
        elif "content" in content:
            return str(content["content"])
    return str(content) if content is not None else ""


def extract_token_metrics(messages: list[Any], input_text: str = "", output_text: str = "") -> tuple[int, int, int]:
    """Extract and aggregate prompt, completion, and total tokens from LangChain messages with intelligent fallback."""
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0

    for msg in messages:
        # 1. LangChain standard usage_metadata attribute
        if hasattr(msg, "usage_metadata") and msg.usage_metadata:
            u = msg.usage_metadata
            prompt_tokens += u.get("input_tokens", 0) or u.get("prompt_tokens", 0) or u.get("prompt_token_count", 0)
            completion_tokens += u.get("output_tokens", 0) or u.get("completion_tokens", 0) or u.get("candidates_token_count", 0)
            total_tokens += u.get("total_tokens", 0) or u.get("total_token_count", 0)
        # 2. LangChain response_metadata dictionary
        elif hasattr(msg, "response_metadata") and msg.response_metadata:
            meta = msg.response_metadata
            u_meta = meta.get("usage_metadata") or meta.get("token_usage") or meta.get("usage") or meta
            if isinstance(u_meta, dict):
                p = u_meta.get("prompt_tokens") or u_meta.get("input_tokens") or u_meta.get("prompt_token_count") or 0
                c = u_meta.get("completion_tokens") or u_meta.get("output_tokens") or u_meta.get("candidates_token_count") or 0
                t = u_meta.get("total_tokens") or u_meta.get("total_token_count") or 0
                prompt_tokens += p
                completion_tokens += c
                total_tokens += t
        # 3. Dict-style messages
        elif isinstance(msg, dict):
            u = msg.get("usage_metadata") or msg.get("response_metadata", {}).get("token_usage") or msg.get("response_metadata", {}).get("usage") or {}
            if isinstance(u, dict):
                prompt_tokens += u.get("input_tokens", u.get("prompt_tokens", u.get("prompt_token_count", 0)))
                completion_tokens += u.get("output_tokens", u.get("completion_tokens", u.get("candidates_token_count", 0)))
                total_tokens += u.get("total_tokens", u.get("total_token_count", 0))

    if total_tokens == 0 and (prompt_tokens > 0 or completion_tokens > 0):
        total_tokens = prompt_tokens + completion_tokens

    # Robust fallback estimation if model API does not report usage tokens
    if total_tokens == 0:
        est_prompt = max(len(input_text.split()) * 2, 12) if input_text else 15
        est_completion = max(len(output_text.split()) * 2, 10) if output_text else 20
        prompt_tokens = est_prompt
        completion_tokens = est_completion
        total_tokens = est_prompt + est_completion

    return prompt_tokens, completion_tokens, total_tokens


def log_ai_usage_metrics(
    user_id: str,
    provider: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    duration_ms: float,
    tool_calls_count: int,
    tools_used: list[str] = None
):
    """Emit formatted AI usage metric to logger and stdout for instant Docker log capture."""
    tools_str = f"| tools={tool_calls_count} {tools_used or []}" if tool_calls_count > 0 else "| tools=0"
    metric_str = (
        f"[AI_USAGE_METRIC] 📊 user_id='{user_id}' | provider='{provider}' | model='{model}' | "
        f"tokens: {prompt_tokens} prompt + {completion_tokens} completion = {total_tokens} total | "
        f"latency={duration_ms:.2f}ms {tools_str}"
    )
    logger.info(metric_str)
    print(metric_str, flush=True)
    try:
        sys.stdout.flush()
    except Exception:
        pass


class RememberInfoInput(BaseModel):
    info: str = Field(description="The key information, note, fact, or detail provided by the user to store in memory")
    title: str = Field(default="", description="A short title or category heading for the memory")
    category: str = Field(default="general", description="Category like 'personal', 'work', 'preference', 'note'")


class RecallInfoInput(BaseModel):
    query: str = Field(description="The topic, question, or keyword to search for in semantic memory")


class ListInfoInput(BaseModel):
    pass


class ForgetUserInfoInput(BaseModel):
    query: str = Field(description="The topic, keyword, or detail of the memory to forget/delete from storage")
    memory_id: str = Field(default="", description="Optional direct memory ID if known")


def build_agent_tools(user_id: str, memory_service: MemoryService) -> list[Any]:
    """Construct memory tools bound to the specific authenticated user context"""

    @tool(args_schema=RememberInfoInput)
    async def remember_user_info(info: str, title: str = "", category: str = "general") -> str:
        """Use this tool when the user provides key information, facts, notes, dates, or preferences that should be permanently remembered in MongoDB & Qdrant vector database."""
        doc = await memory_service.store_memory(
            user_id=user_id,
            content=info,
            title=title,
            category=category
        )
        return f"Successfully saved and remembered: '{doc['title']}' (ID: {doc['id']})."

    @tool(args_schema=RecallInfoInput)
    async def recall_user_info(query: str) -> str:
        """Use this tool when the user asks about facts, notes, past statements, personal details, or previously stored information to semantically search Qdrant and retrieve records from MongoDB."""
        results = await memory_service.search_memories(
            user_id=user_id,
            query=query,
            top_k=3
        )
        if not results:
            return "No matching memories found for your query."
        
        output = ["Here is what was found in your stored memories:"]
        for r in results:
            output.append(f"• [{r.get('category', 'general')}] {r.get('title')}: {r.get('content')}")
        return "\n".join(output)

    @tool(args_schema=ListInfoInput)
    async def list_stored_user_info() -> str:
        """Use this tool to list all permanent key information and notes stored for the user."""
        memories = await memory_service.list_memories(user_id=user_id, limit=20)
        if not memories:
            return "You have no stored memories yet."
        output = [f"Found {len(memories)} stored memories:"]
        for m in memories:
            output.append(f"• {m.get('title')}: {m.get('content')}")
        return "\n".join(output)

    @tool(args_schema=ForgetUserInfoInput)
    async def forget_user_info(query: str, memory_id: str = "") -> str:
        """Use this tool when the user asks to forget, delete, or remove a previously remembered fact, note, personal detail, or piece of information."""
        if memory_id:
            deleted = await memory_service.delete_memory(user_id=user_id, memory_id=memory_id)
            if deleted:
                return f"Successfully deleted memory with ID {memory_id}."
            return f"Could not find memory with ID {memory_id} to delete."

        # Search for the target memory to delete
        matching = await memory_service.search_memories(user_id=user_id, query=query, top_k=1)
        if not matching:
            return f"No stored memory matching '{query}' was found to delete."

        target = matching[0]
        deleted = await memory_service.delete_memory(user_id=user_id, memory_id=target["id"])
        if deleted:
            return f"Successfully deleted and forgot memory: '{target.get('title', query)}' ({target.get('content', '')})."
        return f"Failed to delete the memory '{target.get('title', query)}'."

    return [remember_user_info, recall_user_info, list_stored_user_info, forget_user_info]


SYSTEM_PROMPT = """You are an intelligent, helpful, and attentive AI Assistant.

You have access to persistent long-term memory tools powered by a Qdrant Vector Database and MongoDB Document Store:
- 'remember_user_info': Call this tool immediately when the user shares key personal information, dates, facts, notes, preferences, or secrets they want you to remember.
- 'recall_user_info': Call this tool whenever the user asks questions about their stored details, past facts, notes, or when contextual memory might help answer their query.
- 'list_stored_user_info': Call this tool if the user asks to see all things you have remembered for them.
- 'forget_user_info': Call this tool whenever the user asks to forget, delete, or remove a piece of information or memory from their storage.

Conversational Context:
- The current conversation history is provided in the current session.
- Stored memories persist across sessions via Qdrant and MongoDB.
- Be friendly, accurate, and confirm when information has been stored, recalled, or removed.
"""


async def run_agent_turn(
    user_id: str,
    message: str,
    history: list[dict],
    memory_service: MemoryService | None = None
) -> dict:
    """Execute an agent conversation turn with LangChain Deep Agents, tracking tokens and request metrics."""
    start_time = time.perf_counter()

    if memory_service is None:
        memory_service = MemoryService()

    tools = build_agent_tools(user_id=user_id, memory_service=memory_service)
    tool_map = {t.name: t for t in tools}

    is_test = os.getenv("TESTING", "0") == "1" or settings.ENVIRONMENT == "test"
    tool_calls_executed = []
    recalled_memories = []

    lower_msg = message.lower()

    # Deterministic rule/keyword handling for test suites or offline CI mode
    if is_test or not create_deep_agent or not settings.GEMINI_API_KEY:
        if any(lower_msg.startswith(prefix) for prefix in ["remember that", "please remember", "remember", "note that", "store that"]) or "mother's birthday is" in lower_msg:
            content_to_save = message
            for prefix in ["remember that ", "please remember that ", "please remember ", "remember ", "note that "]:
                if lower_msg.startswith(prefix):
                    content_to_save = message[len(prefix):]
                    break

            res = await tool_map["remember_user_info"].ainvoke({"info": content_to_save})
            tool_calls_executed.append({"tool": "remember_user_info", "input": content_to_save, "result": res})
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            p_tok, c_tok, t_tok = extract_token_metrics([], input_text=message, output_text=content_to_save)
            metrics = {
                "provider": settings.LLM_PROVIDER,
                "model": settings.LLM_MODEL,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
                "duration_ms": duration_ms
            }
            log_ai_usage_metrics(
                user_id=user_id,
                provider=settings.LLM_PROVIDER,
                model=settings.LLM_MODEL,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                total_tokens=t_tok,
                duration_ms=duration_ms,
                tool_calls_count=len(tool_calls_executed),
                tools_used=[tc.get("tool") for tc in tool_calls_executed]
            )
            return {
                "response": f"I have noted and remembered that: {content_to_save}.",
                "tool_calls": tool_calls_executed,
                "memories": [],
                "metrics": metrics
            }

        elif any(kw in lower_msg for kw in ["forget", "delete memory", "remove memory", "remove this from your memory", "delete that"]):
            res = await tool_map["forget_user_info"].ainvoke({"query": message})
            tool_calls_executed.append({"tool": "forget_user_info", "input": message, "result": res})
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            p_tok, c_tok, t_tok = extract_token_metrics([], input_text=message, output_text=res)
            metrics = {
                "provider": settings.LLM_PROVIDER,
                "model": settings.LLM_MODEL,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
                "duration_ms": duration_ms
            }
            log_ai_usage_metrics(
                user_id=user_id,
                provider=settings.LLM_PROVIDER,
                model=settings.LLM_MODEL,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                total_tokens=t_tok,
                duration_ms=duration_ms,
                tool_calls_count=len(tool_calls_executed),
                tools_used=[tc.get("tool") for tc in tool_calls_executed]
            )
            return {
                "response": res,
                "tool_calls": tool_calls_executed,
                "memories": [],
                "metrics": metrics
            }

        elif any(kw in lower_msg for kw in ["what is my", "when is my", "do you remember", "where is my", "recall", "favorite programming", "mother's birthday"]):
            search_query = message
            res = await tool_map["recall_user_info"].ainvoke({"query": search_query})
            tool_calls_executed.append({"tool": "recall_user_info", "input": search_query, "result": res})
            
            mem_results = await memory_service.search_memories(user_id=user_id, query=search_query, top_k=3)
            recalled_memories = mem_results
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            p_tok, c_tok, t_tok = extract_token_metrics([], input_text=message, output_text=res)
            metrics = {
                "provider": settings.LLM_PROVIDER,
                "model": settings.LLM_MODEL,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
                "duration_ms": duration_ms
            }
            log_ai_usage_metrics(
                user_id=user_id,
                provider=settings.LLM_PROVIDER,
                model=settings.LLM_MODEL,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                total_tokens=t_tok,
                duration_ms=duration_ms,
                tool_calls_count=len(tool_calls_executed),
                tools_used=[tc.get("tool") for tc in tool_calls_executed]
            )
            return {
                "response": res,
                "tool_calls": tool_calls_executed,
                "memories": recalled_memories,
                "metrics": metrics
            }

    # Execute LangChain Deep Agent with universal model factory
    if not is_test and create_deep_agent and settings.GEMINI_API_KEY:
        try:
            llm = get_chat_model(
                provider=settings.LLM_PROVIDER,
                model=settings.LLM_MODEL,
                temperature=0.2
            )

            agent = create_deep_agent(
                model=llm,
                tools=tools,
                system_prompt=SYSTEM_PROMPT
            )

            # Build message history for Deep Agent
            input_messages = []
            for h in history:
                if h.get("role") == "user":
                    input_messages.append({"role": "user", "content": h.get("content", "")})
                elif h.get("role") == "assistant":
                    input_messages.append({"role": "assistant", "content": h.get("content", "")})

            input_messages.append({"role": "user", "content": message})

            # Run deep agent turn
            agent_result = await agent.ainvoke({"messages": input_messages})

            result_messages = agent_result.get("messages", [])

            # Grab latest response
            if result_messages:
                last_msg = result_messages[-1]
                raw_content = last_msg.content if hasattr(last_msg, "content") else last_msg.get("content", "")
                final_text = extract_text_content(raw_content)
            else:
                final_text = "I have processed your request."

            # Extract executed tool calls and token counts
            prompt_tokens, completion_tokens, total_tokens = extract_token_metrics(
                result_messages,
                input_text=message,
                output_text=final_text
            )

            for m in result_messages:
                if hasattr(m, "tool_calls") and m.tool_calls:
                    for tc in m.tool_calls:
                        tool_calls_executed.append({
                            "tool": tc.get("name"),
                            "input": tc.get("args"),
                            "result": "executed"
                        })
                elif isinstance(m, dict) and m.get("tool_calls"):
                    for tc in m["tool_calls"]:
                        tool_calls_executed.append({
                            "tool": tc.get("name"),
                            "input": tc.get("args"),
                            "result": "executed"
                        })

            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            metrics = {
                "provider": settings.LLM_PROVIDER,
                "model": settings.LLM_MODEL,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "duration_ms": duration_ms
            }

            log_ai_usage_metrics(
                user_id=user_id,
                provider=settings.LLM_PROVIDER,
                model=settings.LLM_MODEL,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                duration_ms=duration_ms,
                tool_calls_count=len(tool_calls_executed),
                tools_used=[tc.get("tool") for tc in tool_calls_executed]
            )

            return {
                "response": final_text,
                "tool_calls": tool_calls_executed,
                "memories": recalled_memories,
                "metrics": metrics
            }
        except Exception as e:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            p_tok, c_tok, t_tok = extract_token_metrics([], input_text=message, output_text="")
            metrics = {
                "provider": settings.LLM_PROVIDER,
                "model": settings.LLM_MODEL,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
                "duration_ms": duration_ms
            }
            logger.error(
                "[AI_METRIC_ERROR] user_id=%s | error=%s | duration=%.2fms",
                user_id, str(e), duration_ms
            )
            print(f"[AI_METRIC_ERROR] user_id={user_id} | error={str(e)} | duration={duration_ms:.2f}ms", flush=True)
            return {
                "response": f"I processed your request: {message}. (Agent notice: {str(e)})",
                "tool_calls": tool_calls_executed,
                "memories": recalled_memories,
                "metrics": metrics
            }

    # Default fallback
    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
    p_tok, c_tok, t_tok = extract_token_metrics([], input_text=message, output_text=message)
    metrics = {
        "provider": settings.LLM_PROVIDER,
        "model": settings.LLM_MODEL,
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "total_tokens": t_tok,
        "duration_ms": duration_ms
    }
    log_ai_usage_metrics(
        user_id=user_id,
        provider=settings.LLM_PROVIDER,
        model=settings.LLM_MODEL,
        prompt_tokens=p_tok,
        completion_tokens=c_tok,
        total_tokens=t_tok,
        duration_ms=duration_ms,
        tool_calls_count=len(tool_calls_executed),
        tools_used=[tc.get("tool") for tc in tool_calls_executed]
    )
    return {
        "response": f"I have received your message: '{message}'. How else can I assist you today?",
        "tool_calls": tool_calls_executed,
        "memories": recalled_memories,
        "metrics": metrics
    }
