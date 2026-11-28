"""FastAPI endpoints for semantic retrieval and citation-grounded answers."""
import logging
import threading
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from rag import build_service

router = APIRouter(prefix="/rag", tags=["RAG"])
logger = logging.getLogger(__name__)
_lock = threading.Lock()
_service = None


def get_service():
    global _service
    with _lock:
        if _service is None:
            try:
                _service = build_service()
            except Exception as exc:
                logger.warning("RAG unavailable: %s", type(exc).__name__)
                raise HTTPException(status_code=503, detail="RAG service unavailable; check configuration") from exc
        return _service


def close_service():
    global _service
    with _lock:
        if _service is not None:
            _service.close()
            _service = None


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=2000, examples=["重置後多久能送指令？"])
    top_k: int = Field(default=4, ge=1, le=8)
    min_score: float = Field(default=0.25, ge=-1, le=1)

    @field_validator("question")
    @classmethod
    def nonblank(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be blank")
        return value


class Source(BaseModel):
    id: str
    source: str
    page: int | None
    text: str
    score: float


class SearchResult(BaseModel):
    matches: list[Source]


class AnswerResult(BaseModel):
    answerable: bool
    answer: str
    sources: list[Source]


@router.post("/search", response_model=SearchResult)
def semantic_search(query: Query, service=Depends(get_service)):
    try:
        return {"matches": [asdict(h) for h in service.search(query.question, query.top_k, query.min_score)]}
    except Exception as exc:
        logger.warning("Retrieval failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Retrieval failed") from exc


@router.post("/ask", response_model=AnswerResult)
def ask(query: Query, service=Depends(get_service)):
    try:
        return service.ask(query.question, query.top_k, query.min_score)
    except Exception as exc:
        logger.warning("RAG request failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="RAG request failed") from exc
