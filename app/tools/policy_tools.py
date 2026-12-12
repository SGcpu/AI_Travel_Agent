import asyncio
from typing import Optional
from langchain_core.tools import tool

from app.rag.crag import crag_pipeline
from app.schemas.rag import DocType, PolicySearchRequest, PolicySearchResponse


@tool("search_air_india_policy", args_schema=PolicySearchRequest)
async def search_air_india_policy(
    query: str,
    doc_type: Optional[DocType] = None,
    top_k: int = 5,
) -> PolicySearchResponse:
    """
    Search official Air India policy PDFs using Corrective RAG (CRAG):
    Hybrid search + Cross-Encoder grading + query rewriting + Tavily web fallback.
    - When `chunks` are returned, cite `[source_file, Page X]`.
    - When `web_results` are returned (`retrieval_source` is 'pdf_and_web' or 'web_fallback'),
      cite the source URL(s).
    - If `abstained` is True, tell the user you could not find verified policy info.
    """
    # Run CPU-bound embedding + CrossEncoder inference in a worker thread
    # so we don't block FastAPI's async event loop!
    return await asyncio.to_thread(
        crag_pipeline.run,
        query=query,
        doc_type=doc_type,
        top_k=top_k,
    )


all_policy_tools = [search_air_india_policy]