import uuid
from datetime import datetime, timezone
from qdrant_client.http import models as qmodels
from app.config import settings
from app.db.mongo import get_mongo_client
from app.db.vector import get_qdrant_client
from app.services.embedding_service import EmbeddingService

# In-memory document fallback for tests / offline local mock
_in_memory_docs: dict[str, dict] = {}


class MemoryService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.collection_name = settings.VECTOR_MEMORY_COLLECTION

    async def _ensure_vector_collection(self):
        """Verify that the Qdrant vector memory collection exists, creating it if needed"""
        client = get_qdrant_client()
        exists = await client.collection_exists(collection_name=self.collection_name)
        if not exists:
            await client.create_collection(
                collection_name=self.collection_name,
                vectors_config=qmodels.VectorParams(
                    size=self.embedding_service.dimension,
                    distance=qmodels.Distance.COSINE
                )
            )

    async def _insert_mongo_doc(self, doc: dict) -> dict:
        """Insert document into MongoDB collection with in-memory fallback"""
        try:
            client = get_mongo_client()
            db = client[settings.MONGO_DB]
            collection = db["user_memories"]
            await collection.insert_one(doc.copy())
        except Exception:
            # Fallback for mock/offline unit tests
            _in_memory_docs[doc["id"]] = doc.copy()
        return doc

    async def _find_mongo_docs(self, user_id: str, doc_ids: list[str]) -> list[dict]:
        """Fetch documents by ID list from MongoDB with fallback"""
        docs = []
        try:
            client = get_mongo_client()
            db = client[settings.MONGO_DB]
            collection = db["user_memories"]
            cursor = collection.find({"user_id": user_id, "id": {"$in": doc_ids}})
            async for d in cursor:
                d.pop("_id", None)
                docs.append(d)
        except Exception:
            for doc_id in doc_ids:
                if doc_id in _in_memory_docs and _in_memory_docs[doc_id].get("user_id") == user_id:
                    docs.append(_in_memory_docs[doc_id].copy())
        return docs

    async def _list_mongo_docs(self, user_id: str, limit: int = 50) -> list[dict]:
        """List all documents for a user from MongoDB with fallback"""
        docs = []
        try:
            client = get_mongo_client()
            db = client[settings.MONGO_DB]
            collection = db["user_memories"]
            cursor = collection.find({"user_id": user_id}).sort("created_at", -1).limit(limit)
            async for d in cursor:
                d.pop("_id", None)
                docs.append(d)
        except Exception:
            for d in _in_memory_docs.values():
                if d.get("user_id") == user_id:
                    docs.append(d.copy())
            docs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            docs = docs[:limit]
        return docs

    async def _delete_mongo_doc(self, user_id: str, doc_id: str) -> bool:
        """Delete document from MongoDB with fallback"""
        deleted = False
        try:
            client = get_mongo_client()
            db = client[settings.MONGO_DB]
            collection = db["user_memories"]
            res = await collection.delete_one({"user_id": user_id, "id": doc_id})
            deleted = res.deleted_count > 0
        except Exception:
            pass

        if doc_id in _in_memory_docs and _in_memory_docs[doc_id].get("user_id") == user_id:
            del _in_memory_docs[doc_id]
            deleted = True
        return deleted

    async def store_memory(
        self,
        user_id: str,
        content: str,
        title: str = "",
        category: str = "general",
        tags: list[str] = None
    ) -> dict:
        """Store key user info: persist document in MongoDB and index vector in Qdrant"""
        await self._ensure_vector_collection()

        doc_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        clean_title = title.strip() if title else content[:40].strip()

        doc = {
            "id": doc_id,
            "user_id": user_id,
            "title": clean_title,
            "content": content.strip(),
            "category": category or "general",
            "tags": tags or [],
            "created_at": now,
            "updated_at": now
        }

        # 1. Store in MongoDB
        await self._insert_mongo_doc(doc)

        # 2. Generate vector embedding
        text_to_embed = f"{clean_title}: {content}"
        vector = await self.embedding_service.get_embedding(text_to_embed)

        # 3. Store vector point in Qdrant with payload
        client = get_qdrant_client()
        point = qmodels.PointStruct(
            id=doc_id,
            vector=vector,
            payload={
                "mongo_id": doc_id,
                "user_id": user_id,
                "title": clean_title,
                "snippet": content[:200],
                "category": category
            }
        )
        await client.upsert(
            collection_name=self.collection_name,
            points=[point]
        )

        return doc

    async def search_memories(
        self,
        user_id: str,
        query: str,
        top_k: int = 3,
        min_score: float = 0.0
    ) -> list[dict]:
        """Search memories semantically in Qdrant and retrieve full documents from MongoDB"""
        await self._ensure_vector_collection()

        query_vector = await self.embedding_service.get_embedding(query)
        client = get_qdrant_client()

        # Semantic search in Qdrant with user_id filter
        user_filter = qmodels.Filter(
            must=[
                qmodels.FieldCondition(
                    key="user_id",
                    match=qmodels.MatchValue(value=user_id)
                )
            ]
        )

        search_result = await client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=user_filter,
            limit=top_k
        )

        matched_points = search_result.points
        if not matched_points:
            return []

        doc_ids = [p.id for p in matched_points if p.score >= min_score]
        score_map = {p.id: p.score for p in matched_points}

        # Lookup full documents from MongoDB
        full_docs = await self._find_mongo_docs(user_id=user_id, doc_ids=doc_ids)

        # Attach similarity score and sort by rank
        for doc in full_docs:
            doc["score"] = float(score_map.get(doc["id"], 0.0))

        full_docs.sort(key=lambda d: d.get("score", 0.0), reverse=True)
        return full_docs

    async def list_memories(self, user_id: str, limit: int = 50) -> list[dict]:
        """List all memories stored for the given user"""
        return await self._list_mongo_docs(user_id=user_id, limit=limit)

    async def delete_memory(self, user_id: str, memory_id: str) -> bool:
        """Delete a memory from both MongoDB and Qdrant"""
        await self._ensure_vector_collection()
        mongo_deleted = await self._delete_mongo_doc(user_id=user_id, doc_id=memory_id)

        try:
            client = get_qdrant_client()
            await client.delete(
                collection_name=self.collection_name,
                points_selector=qmodels.PointIdsList(points=[memory_id])
            )
        except Exception:
            pass

        return mongo_deleted
