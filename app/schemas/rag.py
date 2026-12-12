from typing import Literal, Optional, List
from pydantic import BaseModel, Field


DocType = Literal[
    "conditions_of_carriage",
    "booking_fare_rules",
    "hand_baggage",
]


class PolicyChunk(BaseModel):
    """Add fields for a retrieved & reranked chunk:"""
    content: str
    doc_type: DocType
    source_file: str
    page_number: int = Field(ge=1)
    section_title: Optional[str] = None
    has_table: bool = False
    rerank_score: Optional[float] = None
    
    """Add a @property or helper method `citation(self) -> str`"""
    # returning e.g. f"[{self.source_file}, Page {self.page_number}]"
    
    @property
    def citation(self) -> str:
        return f"[{self.source_file}, Page {self.page_number}]"


class PolicySearchRequest(BaseModel):
    query: str = Field(min_length=3)
    doc_type: Optional[DocType] = None
    top_k: int = Field(default=5, ge=1, le=10)
    


CRAGGrade = Literal["correct", "ambiguous", "incorrect"]
RetrievalSource = Literal["pdf", "pdf_and_web", "web_fallback", "none"]


class PolicySearchResponse(BaseModel):
    success: bool
    abstained: bool = False
    abstention_reason: Optional[str] = None
    crag_grade: CRAGGrade = "correct"
    retrieval_source: RetrievalSource = "pdf"
    rewritten_query: Optional[str] = None
    chunks: List[PolicyChunk] = Field(default_factory=list)
    web_results: List[str] = Field(default_factory=list)
    