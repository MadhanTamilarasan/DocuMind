from pydantic import BaseModel, Field
from typing import List, Optional

class Entity(BaseModel):
    name: str = Field(..., description="The name of the entity extracted (e.g., 'Acme Corp', 'May 20, 2026')")
    category: str = Field(..., description="The category of the entity (e.g., 'Organization', 'Date', 'Person', 'Currency', 'Location')")
    context: str = Field(..., description="The context or sentence where the entity was found")
    confidence: float = Field(..., description="Confidence score from 0.0 to 1.0 of the extraction accuracy")

class DocumentAnalysis(BaseModel):
    title: str = Field(..., description="Cleaned title or type of the document")
    summary: str = Field(..., description="A detailed paragraph summarizing the document core contents")
    key_points: List[str] = Field(..., description="Bullet points highlighting key facts, agreements, or findings")
    entities: List[Entity] = Field(..., description="List of key entities extracted from the text")

class TaskResponse(BaseModel):
    task_id: str
    status: str  # PENDING, PROCESSING, COMPLETED, FAILED
    error: Optional[str] = None
    created_at: float
    updated_at: float
    analysis: Optional[DocumentAnalysis] = None

class Citation(BaseModel):
    page_number: int = Field(..., description="1-indexed page number where the snippet was found")
    snippet: str = Field(..., description="The exact text snippet that supports the answer")

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str = Field(..., description="The clear, direct answer to the user's question based on the document context")
    confidence: float = Field(..., description="Confidence score from 0.0 to 1.0 representing how accurately the context answers the query")
    explanation: str = Field(..., description="Short explanation of why this confidence level was assigned")
    citations: List[Citation] = Field(default=[], description="List of source citations with page numbers and supporting text snippets")
