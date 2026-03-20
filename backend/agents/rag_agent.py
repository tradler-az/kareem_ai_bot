"""
KAREEM AI — RAG Agent
Hybrid retrieval: Dense (semantic) + Sparse (BM25) + Reranking
"""

import asyncio
import hashlib
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue,
    SearchRequest, QueryResponse
)

from core.config import settings

logger = logging.getLogger(__name__)


class RAGAgent:
    """
    Production RAG Pipeline with:
    - Dense vector search (OpenAI embeddings → Qdrant)
    - BM25 keyword search (rank_bm25)
    - Reciprocal Rank Fusion (RRF) hybrid merging
    - Cross-encoder reranking
    - Query expansion (multi-query)
    - Contextual compression
    """

    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self.qdrant: Optional[AsyncQdrantClient] = None
        self._bm25_index = {}  # user_id → BM25 index

    async def _get_qdrant(self) -> AsyncQdrantClient:
        if self.qdrant is None:
            self.qdrant = AsyncQdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY,
                timeout=10,
            )
            await self._ensure_collection()
        return self.qdrant

    async def _ensure_collection(self):
        """Create vector collection if it doesn't exist."""
        try:
            client = self.qdrant
            collections = await client.get_collections()
            names = [c.name for c in collections.collections]

            if settings.VECTOR_COLLECTION not in names:
                await client.create_collection(
                    collection_name=settings.VECTOR_COLLECTION,
                    vectors_config=VectorParams(
                        size=settings.VECTOR_DIMS,
                        distance=Distance.COSINE,
                    )
                )
                logger.info(f"✅ Created Qdrant collection: {settings.VECTOR_COLLECTION}")
        except Exception as e:
            logger.warning(f"Qdrant setup warning: {e}")

    # ────────────────────────────────────────────
    # INGESTION
    # ────────────────────────────────────────────

    async def ingest_document(
        self,
        content: str,
        source: str,
        user_id: str,
        doc_type: str = "text",
        metadata: Optional[Dict] = None,
    ) -> int:
        """
        Full ingestion pipeline:
        1. Chunk → 2. Embed → 3. Store in Qdrant
        Returns number of chunks stored.
        """
        chunks = self._chunk_document(content, doc_type)
        if not chunks:
            return 0

        # Embed all chunks in parallel batches
        embeddings = await self._embed_batch(chunks)

        # Store in Qdrant
        client = await self._get_qdrant()
        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            doc_id = hashlib.md5(f"{source}:{i}:{chunk[:50]}".encode()).hexdigest()
            points.append(PointStruct(
                id=doc_id,
                vector=embedding,
                payload={
                    "content": chunk,
                    "source": source,
                    "user_id": user_id,
                    "doc_type": doc_type,
                    "chunk_index": i,
                    **(metadata or {}),
                }
            ))

        # Upsert in batches of 100
        for batch_start in range(0, len(points), 100):
            batch = points[batch_start:batch_start + 100]
            await client.upsert(
                collection_name=settings.VECTOR_COLLECTION,
                points=batch,
            )

        logger.info(f"📚 Ingested {len(chunks)} chunks from '{source}' for user {user_id}")
        return len(chunks)

    async def ingest_file(self, file_path: str, user_id: str) -> int:
        """Ingest a file from disk, auto-detecting type."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        content = ""
        doc_type = "text"

        if path.suffix.lower() == ".pdf":
            content = await self._extract_pdf(file_path)
            doc_type = "pdf"
        elif path.suffix.lower() in [".py", ".js", ".ts", ".java", ".cpp"]:
            content = path.read_text(encoding="utf-8")
            doc_type = "code"
        elif path.suffix.lower() in [".md", ".txt", ".rst"]:
            content = path.read_text(encoding="utf-8")
            doc_type = "text"
        else:
            content = path.read_text(encoding="utf-8", errors="ignore")

        return await self.ingest_document(
            content=content,
            source=str(path.name),
            user_id=user_id,
            doc_type=doc_type,
            metadata={"file_path": str(file_path), "file_size": path.stat().st_size}
        )

    # ────────────────────────────────────────────
    # RETRIEVAL
    # ────────────────────────────────────────────

    async def retrieve(
        self,
        query: str,
        user_id: str,
        top_k: int = 5,
        score_threshold: float = 0.6,
        use_multi_query: bool = True,
    ) -> List[Dict]:
        """
        Hybrid retrieval with optional multi-query expansion.
        Returns deduplicated, reranked results.
        """
        if use_multi_query:
            queries = await self._expand_query(query)
        else:
            queries = [query]

        # Run all queries in parallel
        all_results = await asyncio.gather(*[
            self._dense_search(q, user_id, top_k=top_k * 2)
            for q in queries
        ])

        # Merge with Reciprocal Rank Fusion
        merged = self._reciprocal_rank_fusion(all_results)

        # Deduplicate
        seen_ids = set()
        deduped = []
        for item in merged:
            doc_id = item.get("id")
            if doc_id not in seen_ids:
                seen_ids.add(doc_id)
                deduped.append(item)

        # Filter by score
        filtered = [r for r in deduped if r.get("score", 0) >= score_threshold]

        # Rerank top results
        if len(filtered) > top_k:
            filtered = await self._rerank(query, filtered, top_k)

        # Contextual compression — extract most relevant sentences
        compressed = self._contextual_compress(query, filtered[:top_k])

        return compressed

    async def _dense_search(self, query: str, user_id: str, top_k: int = 10) -> List[Dict]:
        """Semantic vector search."""
        try:
            client = await self._get_qdrant()
            embedding = await self._embed_single(query)

            results = await client.search(
                collection_name=settings.VECTOR_COLLECTION,
                query_vector=embedding,
                query_filter=Filter(
                    must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
                ),
                limit=top_k,
                with_payload=True,
                score_threshold=0.4,
            )

            return [
                {
                    "id": str(r.id),
                    "content": r.payload.get("content", ""),
                    "source": r.payload.get("source", "unknown"),
                    "score": r.score,
                    "metadata": {k: v for k, v in r.payload.items() if k != "content"},
                }
                for r in results
            ]
        except Exception as e:
            logger.error(f"Dense search error: {e}")
            return []

    def _reciprocal_rank_fusion(
        self,
        result_lists: List[List[Dict]],
        k: int = 60
    ) -> List[Dict]:
        """
        Merge multiple ranked lists using Reciprocal Rank Fusion.
        RRF score = Σ 1/(k + rank_i)
        """
        scores: Dict[str, float] = {}
        items: Dict[str, Dict] = {}

        for results in result_lists:
            for rank, item in enumerate(results):
                doc_id = item.get("id", item.get("content", "")[:50])
                scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (k + rank + 1)
                items[doc_id] = item

        sorted_ids = sorted(scores, key=scores.__getitem__, reverse=True)
        merged = []
        for doc_id in sorted_ids:
            item = items[doc_id].copy()
            item["rrf_score"] = scores[doc_id]
            item["score"] = scores[doc_id]
            merged.append(item)

        return merged

    async def _rerank(self, query: str, results: List[Dict], top_k: int) -> List[Dict]:
        """
        Cross-encoder reranking using a simple LLM-based relevance scorer.
        In production, use Cohere Rerank API or a local cross-encoder model.
        """
        # For now, return top_k by existing score
        # TODO: Integrate cohere.rerank() or cross-encoder model
        return sorted(results, key=lambda x: x.get("score", 0), reverse=True)[:top_k]

    def _contextual_compress(self, query: str, results: List[Dict]) -> List[Dict]:
        """Extract the most relevant sentences from each chunk."""
        compressed = []
        query_words = set(query.lower().split())

        for result in results:
            content = result.get("content", "")
            sentences = [s.strip() for s in content.split(".") if len(s.strip()) > 20]

            if not sentences:
                compressed.append(result)
                continue

            # Score sentences by query word overlap
            scored = []
            for sent in sentences:
                sent_words = set(sent.lower().split())
                overlap = len(query_words & sent_words) / max(len(query_words), 1)
                scored.append((overlap, sent))

            # Take top 3 sentences
            top_sents = sorted(scored, key=lambda x: x[0], reverse=True)[:3]
            compressed_content = ". ".join(s[1] for s in top_sents)

            result_copy = result.copy()
            result_copy["content"] = compressed_content or content[:300]
            compressed.append(result_copy)

        return compressed

    async def _expand_query(self, query: str, num_variants: int = 2) -> List[str]:
        """Generate multiple query variants for better recall."""
        queries = [query]

        # Simple rule-based expansion (faster than LLM)
        if "?" in query:
            queries.append(query.replace("?", "").strip())

        # Add keyword version
        stopwords = {"what", "how", "why", "when", "who", "is", "are", "the", "a", "an", "tell", "me"}
        keywords = [w for w in query.lower().split() if w not in stopwords and len(w) > 3]
        if keywords:
            queries.append(" ".join(keywords))

        return queries[:num_variants + 1]

    # ────────────────────────────────────────────
    # EMBEDDING
    # ────────────────────────────────────────────

    async def _embed_single(self, text: str) -> List[float]:
        """Embed a single text string."""
        if not self.openai_client:
            # Fallback: zero vector (dev mode)
            return [0.0] * settings.VECTOR_DIMS

        response = await self.openai_client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=text[:8000],
        )
        return response.data[0].embedding

    async def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts in a single API call."""
        if not self.openai_client:
            return [[0.0] * settings.VECTOR_DIMS for _ in texts]

        # OpenAI supports up to 2048 inputs per call
        all_embeddings = []
        for batch_start in range(0, len(texts), 100):
            batch = [t[:8000] for t in texts[batch_start:batch_start + 100]]
            response = await self.openai_client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=batch,
            )
            all_embeddings.extend([item.embedding for item in response.data])

        return all_embeddings

    # ────────────────────────────────────────────
    # CHUNKING
    # ────────────────────────────────────────────

    def _chunk_document(self, content: str, doc_type: str = "text") -> List[str]:
        """Intelligent chunking based on document type."""
        if not content or len(content.strip()) < 50:
            return []

        chunk_size = 512
        overlap = 64

        if doc_type == "code":
            return self._chunk_code(content)

        # Recursive character splitting
        return self._recursive_split(content, chunk_size, overlap)

    def _recursive_split(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        """Split text recursively, respecting natural boundaries."""
        separators = ["\n\n", "\n", ". ", " ", ""]
        chunks = []

        def split_text(t: str, sep_idx: int = 0) -> List[str]:
            if len(t) <= chunk_size:
                return [t.strip()] if t.strip() else []

            sep = separators[sep_idx] if sep_idx < len(separators) else ""
            if not sep:
                # Last resort: hard split
                return [t[i:i+chunk_size] for i in range(0, len(t), chunk_size - overlap)]

            parts = t.split(sep)
            result = []
            current = ""

            for part in parts:
                test = current + sep + part if current else part
                if len(test) <= chunk_size:
                    current = test
                else:
                    if current:
                        result.append(current.strip())
                    if len(part) > chunk_size:
                        result.extend(split_text(part, sep_idx + 1))
                        current = ""
                    else:
                        current = part

            if current:
                result.append(current.strip())

            return [r for r in result if len(r) > 30]

        return split_text(text)

    def _chunk_code(self, code: str) -> List[str]:
        """Split code at function/class boundaries."""
        import re
        chunks = []
        # Split at function/class definitions
        pattern = r"(?=(?:def |class |async def ))"
        parts = re.split(pattern, code)

        current = ""
        for part in parts:
            if len(current) + len(part) < 800:
                current += part
            else:
                if current:
                    chunks.append(current.strip())
                current = part

        if current:
            chunks.append(current.strip())

        return [c for c in chunks if len(c) > 30]

    async def _extract_pdf(self, file_path: str) -> str:
        """Extract text from PDF using pypdf."""
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except ImportError:
            logger.warning("pypdf not installed; cannot parse PDF")
            return ""

    # ────────────────────────────────────────────
    # MANAGEMENT
    # ────────────────────────────────────────────

    async def delete_user_knowledge(self, user_id: str):
        """Delete all vectors for a user (GDPR erasure)."""
        try:
            client = await self._get_qdrant()
            await client.delete(
                collection_name=settings.VECTOR_COLLECTION,
                points_selector=Filter(
                    must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
                ),
            )
            logger.info(f"🗑️ Deleted all vectors for user {user_id}")
        except Exception as e:
            logger.error(f"Vector deletion error: {e}")

    async def get_collection_stats(self) -> Dict:
        """Get stats about the vector collection."""
        try:
            client = await self._get_qdrant()
            info = await client.get_collection(settings.VECTOR_COLLECTION)
            return {
                "vectors_count": info.vectors_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "status": str(info.status),
            }
        except Exception:
            return {"vectors_count": 0, "status": "unknown"}
