# Feature Specification: LangChain Gemini Deep Agent with Two-Tier Semantic Memory

- **Feature Name**: `feature_langchain_gemini_agent`
- **Target Component**: Backend Agent Service (`app/services/agent_service.py`), Memory Service (`app/services/memory_service.py`), Embedding Service (`app/services/embedding_service.py`), Agent Router (`app/api/agent.py`), Frontend Chat Component (`AIAssistantApp.jsx`)
- **Status**: Approved & Active
- **Related Constitution Articles**: Article I (TDD Mandate), Article II (Enterprise Specs), Article IV (6-Stage Lifecycle), Article V (Mandatory Run Report), Article VI (Graphify Sync)

---

## 1. Overview & Business Objectives

Integrate a **LangChain Deep Agent** powered by Google Gemini (`ChatGoogleGenerativeAI` / `gemini-2.5-flash` or configurable) with custom tools to maintain an assistant persona and manage persistent personal memories for authenticated users.

### Core Capabilities:
1. **Interactive Conversational Loop**: In-memory ephemeral conversation session passed from client state per turn. Users can reset or start fresh sessions at will without database conversational clutter.
2. **Two-Tier Persistent Memory System**:
   - **Qdrant Vector DB**: Indexes vector embeddings (via `models/text-embedding-004`) for fast semantic similarity search.
   - **MongoDB Document Store**: Persists full document records (`user_memories` collection) and fulfills detailed document lookups based on top Qdrant `mongo_id` matches.
3. **Agent Memory Tools**:
   - `remember_user_info`: Takes user-provided facts/notes, writes the document to MongoDB, generates vectors, and upserts into Qdrant.
   - `recall_user_info`: Takes natural language query, performs Qdrant semantic vector search, retrieves full document payload from MongoDB, and presents facts back to the LLM agent.
   - `list_user_memories`: Lists existing stored memories for the user.
   - `delete_user_memory`: Deletes a memory from MongoDB and Qdrant.

---

## 2. Technical Architecture & Component Contracts

### 2.1 Configuration (`app/config.py`)
- `GEMINI_API_KEY`: str = `AIzaSyDc-IQ6YS47z_wrFkRImPNBZFStE0dA0cs`
- `GEMINI_MODEL`: str = `gemini-2.5-flash`
- `EMBEDDING_MODEL`: str = `models/text-embedding-004`
- `VECTOR_MEMORY_COLLECTION`: str = `user_memories`

### 2.2 Embedding Service (`app/services/embedding_service.py`)
- `get_text_embedding(text: str) -> list[float]`: Generates dense float vector.
- In test mode (`TESTING=1` or `ENVIRONMENT=test`), generates deterministic 768-dim mock vectors to guarantee zero network latency and prevent quota exhaustion.

### 2.3 Two-Tier Memory Service (`app/services/memory_service.py`)
- **MongoDB Schema (`user_memories`)**:
  ```json
  {
    "id": "uuid-string",
    "user_id": "user-uuid-or-email",
    "title": "Optional Title",
    "content": "Detailed text / memory information",
    "category": "personal | work | note | reminder",
    "tags": ["list", "of", "tags"],
    "created_at": "ISO timestamp",
    "updated_at": "ISO timestamp"
  }
  ```
- **Qdrant Vector Payload**:
  - `id`: Numeric/UUID point ID
  - `vector`: 768-dim float vector
  - `payload`: `{"mongo_id": doc_id, "user_id": user_id, "snippet": preview_text, "category": category}`
- **Operations**:
  - `store_memory(user_id: str, content: str, title: str = "", category: str = "general") -> dict`
  - `search_memories(user_id: str, query: str, top_k: int = 3, min_score: float = 0.4) -> list[dict]`
  - `list_memories(user_id: str, limit: int = 50) -> list[dict]`
  - `delete_memory(user_id: str, memory_id: str) -> bool`

### 2.4 LangChain Agent (`app/services/agent_service.py`)
- Tool definitions bound with user authentication context.
- System prompt enforcing the Assistant persona: helpful, structured, proactive in remembering and recalling stored facts when prompted.

### 2.5 API Endpoints (`app/api/agent.py`)
- `POST /api/agent/chat`: Process message in current session context.
  - Body: `{ "message": str, "history": [{"role": "user"|"assistant", "content": str}] }`
  - Headers: `Authorization: Bearer <jwt_token>`
  - Response: `{ "response": str, "tool_calls": [...], "memories": [...] }`
- `GET /api/agent/memories`: Return list of user's stored memories.
- `DELETE /api/agent/memories/{memory_id}`: Delete specific memory.

### 2.6 Frontend Interactive Integration (`AIAssistantApp.jsx`)
- Interactive chat sends messages and session history to `/api/agent/chat`.
- "Start New Session" / "Reset Chat" button clears the ephemeral conversation state while leaving persistent memory in Qdrant + MongoDB.

---

## 3. TDD Test Plan (`tests/test_memory_service.py` & `tests/test_agent.py`)

1. Test storing memory saves to MongoDB and indexes vector in Qdrant.
2. Test semantic search retrieves top Qdrant vector match and loads document from MongoDB.
3. Test isolation across different `user_id`s (User A cannot access User B's memories).
4. Test tool executions (`remember_user_info`, `recall_user_info`).
5. Test `/api/agent/chat` endpoint and conversation turn processing.
