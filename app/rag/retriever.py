import pickle
import re
from typing import Optional
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from sentence_transformers import CrossEncoder

from app.core.config import settings
from app.schemas.rag import DocType, PolicyChunk, PolicySearchResponse


class AirIndiaRetriever:
    """Lazy-loaded Hybrid (Chroma + BM25 RRF) + Cross-Encoder retriever."""

    def __init__(self, abstention_threshold: float = -3.0) -> None:
        self.abstention_threshold = abstention_threshold
        self._vectorstore: Optional[Chroma] = None
        self._bm25 = None
        self._docs: list[Document] = []
        self._reranker: Optional[CrossEncoder] = None

    def _ensure_loaded(self) -> None:
        """Load models and indexes once on first query (avoids slow import-time startup)."""
        if self._vectorstore is not None:
            return

        embeddings = HuggingFaceEmbeddings(
            model_name=settings.RAG_EMBEDDING_MODEL,
            encode_kwargs={"normalize_embeddings": True},
        )
        self._vectorstore = Chroma(
            collection_name="air_india_policies",
            persist_directory=settings.RAG_CHROMA_DIR,
            embedding_function=embeddings,
        )

        with open(settings.RAG_BM25_PATH, "rb") as f:
            bm25_bundle = pickle.load(f)
        self._bm25 = bm25_bundle["bm25"]
        self._docs = bm25_bundle["docs"]

        self._reranker = CrossEncoder(settings.RAG_RERANK_MODEL)

    def _dense_search(
        self, query: str, doc_type: Optional[DocType] = None, k: int = 15
    ) -> list[Document]:
        where_filter = {"doc_type": doc_type} if doc_type else None
        return self._vectorstore.similarity_search(query, k=k, filter=where_filter)

    def _bm25_search(
        self, query: str, doc_type: Optional[DocType] = None, k: int = 15
    ) -> list[Document]:
        tokens = re.findall(r"\w+", query.lower())
        if not tokens:
            return []

        scores = self._bm25.get_scores(tokens)
        scored_indices = sorted(
            range(len(scores)), key=lambda idx: scores[idx], reverse=True
        )

        results: list[Document] = []
        for idx in scored_indices:
            if scores[idx] <= 0:
                break
            doc = self._docs[idx]
            if doc_type and doc.metadata.get("doc_type") != doc_type:
                continue
            results.append(doc)
            if len(results) >= k:
                break
        return results

    @staticmethod
    def _reciprocal_rank_fusion(
        dense_docs: list[Document],
        bm25_docs: list[Document],
        rrf_k: int = 60,
        max_candidates: int = 20,
    ) -> list[Document]:
        """Fuse two ranked Document lists using RRF: sum(1 / (rrf_k + rank))."""
        rrf_scores: dict[str, float] = {}
        doc_by_id: dict[str, Document] = {}

        for rank, doc in enumerate(dense_docs, start=1):
            cid = doc.metadata["chunk_id"]
            doc_by_id[cid] = doc
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

        for rank, doc in enumerate(bm25_docs, start=1):
            cid = doc.metadata["chunk_id"]
            doc_by_id[cid] = doc
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

        sorted_ids = sorted(rrf_scores, key=lambda cid: rrf_scores[cid], reverse=True)
        return [doc_by_id[cid] for cid in sorted_ids[:max_candidates]]

    def search(
        self, query: str, doc_type: Optional[DocType] = None, top_k: int = 5
    ) -> PolicySearchResponse:
        self._ensure_loaded()

        dense_docs = self._dense_search(query, doc_type=doc_type, k=15)
        bm25_docs = self._bm25_search(query, doc_type=doc_type, k=15)
        candidates = self._reciprocal_rank_fusion(dense_docs, bm25_docs, max_candidates=20)

        if not candidates:
            return PolicySearchResponse(
                success=True,
                abstained=True,
                abstention_reason="No matching policy sections found.",
                chunks=[],
            )

        # Stage 2: Cross-Encoder scores (query, passage) pairs jointly
        pairs = [(query, doc.page_content) for doc in candidates]
        rerank_scores = self._reranker.predict(pairs)

        scored_candidates = sorted(
            zip(candidates, rerank_scores),
            key=lambda item: float(item[1]),
            reverse=True,
        )

        top_score = float(scored_candidates[0][1])
        if top_score < self.abstention_threshold:
            return PolicySearchResponse(
                success=True,
                abstained=True,
                abstention_reason=(
                    f"Top relevance score ({top_score:.2f}) is below threshold "
                    f"({self.abstention_threshold}). Refusing to guess."
                ),
                chunks=[],
            )

        chunks: list[PolicyChunk] = []
        for doc, score in scored_candidates[:top_k]:
            meta = doc.metadata
            chunks.append(
                PolicyChunk(
                    content=doc.page_content,
                    doc_type=meta["doc_type"],
                    source_file=meta["source_file"],
                    page_number=int(meta["page_number"]),
                    section_title=meta.get("section_title") or None,
                    has_table=bool(meta.get("has_table", False)),
                    rerank_score=round(float(score), 4),
                )
            )

        return PolicySearchResponse(success=True, abstained=False, chunks=chunks)


air_india_retriever = AirIndiaRetriever()