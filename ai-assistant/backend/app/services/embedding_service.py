import os
import math
import hashlib
from app.config import settings

try:
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
except ImportError:
    GoogleGenerativeAIEmbeddings = None


class EmbeddingService:
    def __init__(self):
        self.dimension = 768
        self.is_test_mode = os.getenv("TESTING", "0") == "1" or settings.ENVIRONMENT == "test"
        self._cloud_embeddings = None

        if not self.is_test_mode and GoogleGenerativeAIEmbeddings and settings.GEMINI_API_KEY:
            try:
                self._cloud_embeddings = GoogleGenerativeAIEmbeddings(
                    model=settings.EMBEDDING_MODEL,
                    google_api_key=settings.GEMINI_API_KEY
                )
            except Exception:
                self._cloud_embeddings = None

    def _generate_deterministic_vector(self, text: str) -> list[float]:
        """Generate a deterministic 768-dim normalized embedding for test/mock environments"""
        vector = [0.0] * self.dimension
        words = text.lower().strip().split()
        
        for word in words:
            # Hash each word into vector buckets
            h = hashlib.sha256(word.encode("utf-8")).digest()
            for i in range(min(len(h), self.dimension)):
                idx = (int(h[i]) * 23 + i) % self.dimension
                val = (float(h[i]) - 128.0) / 128.0
                vector[idx] += val

        # Add overall string hash
        full_hash = hashlib.sha256(text.encode("utf-8")).digest()
        for i in range(min(len(full_hash), self.dimension)):
            idx = (i * 29) % self.dimension
            vector[idx] += (float(full_hash[i]) - 128.0) / 256.0

        # L2 Normalize
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]
        else:
            vector[0] = 1.0
        return vector

    async def get_embedding(self, text: str) -> list[float]:
        """Generate vector embedding for the given text"""
        if self.is_test_mode or not self._cloud_embeddings:
            return self._generate_deterministic_vector(text)

        try:
            # LangChain GoogleGenerativeAIEmbeddings supports async aembed_query
            if hasattr(self._cloud_embeddings, "aembed_query"):
                return await self._cloud_embeddings.aembed_query(text)
            return self._cloud_embeddings.embed_query(text)
        except Exception:
            # Graceful fallback to deterministic generator if API is unreachable
            return self._generate_deterministic_vector(text)
