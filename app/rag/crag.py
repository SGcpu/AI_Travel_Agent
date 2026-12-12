import os
import re
from typing import Optional
from tavily import TavilyClient

from app.rag.retriever import air_india_retriever
from app.schemas.rag import (
    CRAGGrade,
    DocType,
    PolicyChunk,
    PolicySearchResponse,
)

# Light travel/airline scope guard so completely off-topic queries still abstain
TRAVEL_SCOPE_HINTS = (
    "air india", "flight", "baggage", "luggage", "cabin", "carry-on",
    "check-in", "checkin", "boarding", "ticket", "fare", "refund",
    "cancel", "reissue", "no-show", "pet", "infant", "wheelchair",
    "passport", "visa", "seat", "upgrade", "lounge", "mileage", "airline",
)

QUERY_EXPANSIONS = {
    r"\bbaggae\b": "baggage",
    r"\blugage\b": "luggage",
    r"\bcarry[- ]?on\b": "hand baggage cabin",
    r"\btkt\b": "ticket",
    r"\bcancel\b": "cancellation refund",
    r"\bintl\b": "international",
    r"\bdom\b": "domestic",
}


class CorrectiveRAG:
    """
    Corrective RAG (CRAG) orchestrator around AirIndiaRetriever:
      1. Retrieve local PDF chunks + Cross-Encoder scores
      2. Grade relevance -> 'correct' | 'ambiguous' | 'incorrect'
      3. Knowledge Refinement (filter out low-scoring noise chunks)
      4. Query Rewrite + retry if 'ambiguous' or 'incorrect'
      5. Corrective Tavily Web Fallback for travel queries when PDFs lack coverage
    """

    def __init__(
        self,
        high_threshold: float = 1.0,
        low_threshold: float = -3.0,
        min_chunk_score: float = -2.0,
    ) -> None:
        self.high_threshold = high_threshold
        self.low_threshold = low_threshold
        self.min_chunk_score = min_chunk_score
        api_key = os.getenv("TAVILY_API_KEY")
        self._tavily = TavilyClient(api_key=api_key) if api_key else None

    def _grade(self, response: PolicySearchResponse) -> CRAGGrade:
        if response.abstained or not response.chunks:
            return "incorrect"
        top_score = response.chunks[0].rerank_score
        if top_score is None or top_score < self.low_threshold:
            return "incorrect"
        if top_score < self.high_threshold:
            return "ambiguous"
        return "correct"

    def _refine_chunks(self, chunks: list[PolicyChunk]) -> list[PolicyChunk]:
        """Knowledge Refinement: strip out noisy tail chunks below min_chunk_score."""
        refined = [
            c for c in chunks
            if c.rerank_score is not None and c.rerank_score >= self.min_chunk_score
        ]
        return refined or chunks[:1]

    @staticmethod
    def _rewrite_query(query: str) -> str:
        rewritten = query.strip()
        for pattern, replacement in QUERY_EXPANSIONS.items():
            rewritten = re.sub(pattern, replacement, rewritten, flags=re.IGNORECASE)
        if "air india" not in rewritten.lower():
            rewritten = f"Air India {rewritten}"
        return rewritten

    @staticmethod
    def _is_travel_related(query: str) -> bool:
        q = query.lower()
        return any(hint in q for hint in TRAVEL_SCOPE_HINTS)

    def _web_fallback(self, query: str, max_results: int = 3) -> list[str]:
        if not self._tavily:
            return []
        try:
            res = self._tavily.search(query=query, max_results=max_results)
            return [
                f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['content'][:350]}"
                for r in res.get("results", [])
            ]
        except Exception:
            return []

    def run(
        self,
        query: str,
        doc_type: Optional[DocType] = None,
        top_k: int = 5,
    ) -> PolicySearchResponse:
        # 1. Initial local PDF retrieval
        initial = air_india_retriever.search(query=query, doc_type=doc_type, top_k=top_k)
        grade = self._grade(initial)

        # Fast path: high-confidence PDF hit
        if grade == "correct":
            return PolicySearchResponse(
                success=True,
                abstained=False,
                crag_grade="correct",
                retrieval_source="pdf",
                chunks=self._refine_chunks(initial.chunks),
            )

        # 2. Rewrite query & retry local PDFs once
        rewritten = self._rewrite_query(query)
        retried = air_india_retriever.search(query=rewritten, doc_type=doc_type, top_k=top_k)
        retried_grade = self._grade(retried)

        # Pick whichever local attempt scored better
        best = retried if self._top_score(retried) > self._top_score(initial) else initial
        best_grade = self._grade(best)

        if best_grade == "correct":
            return PolicySearchResponse(
                success=True,
                abstained=False,
                crag_grade="correct",
                retrieval_source="pdf",
                rewritten_query=rewritten,
                chunks=self._refine_chunks(best.chunks),
            )

        # 3. Off-topic guard: don't trigger web fallback for non-travel queries
        if not self._is_travel_related(query):
            return PolicySearchResponse(
                success=True,
                abstained=True,
                abstention_reason="Query is outside Air India / travel policy scope.",
                crag_grade="incorrect",
                retrieval_source="none",
                rewritten_query=rewritten,
            )

        # 4. Corrective Web Fallback via Tavily
        web_snippets = self._web_fallback(rewritten)

        if best_grade == "ambiguous":
            return PolicySearchResponse(
                success=True,
                abstained=False,
                crag_grade="ambiguous",
                retrieval_source="pdf_and_web" if web_snippets else "pdf",
                rewritten_query=rewritten,
                chunks=self._refine_chunks(best.chunks),
                web_results=web_snippets,
            )

        # best_grade == "incorrect" -> discard bad PDF chunks, rely on web fallback if found
        if web_snippets:
            return PolicySearchResponse(
                success=True,
                abstained=False,
                crag_grade="incorrect",
                retrieval_source="web_fallback",
                rewritten_query=rewritten,
                chunks=[],
                web_results=web_snippets,
            )

        return PolicySearchResponse(
            success=True,
            abstained=True,
            abstention_reason="No relevant Air India PDF or web policy results found.",
            crag_grade="incorrect",
            retrieval_source="none",
            rewritten_query=rewritten,
        )

    @staticmethod
    def _top_score(res: PolicySearchResponse) -> float:
        if not res.chunks or res.chunks[0].rerank_score is None:
            return -999.0
        return res.chunks[0].rerank_score


crag_pipeline = CorrectiveRAG()
