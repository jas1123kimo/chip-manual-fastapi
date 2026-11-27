"""晶片手冊搜尋 API。啟動指令見 README.md。"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, field_validator

from pdf_lookup import find_evidence

MANUAL = Path(__file__).with_name("demo_manual.pdf")
app = FastAPI(
    title="晶片手冊搜尋 API",
    description="輸入中文問題或英文關鍵字，取得 DEMO-01 示範手冊的原文和頁碼。",
)


class SearchRequest(BaseModel):
    question: str = Field(examples=["重置後多久能送指令？"])

    @field_validator("question")
    @classmethod
    def require_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("請輸入問題或關鍵字")
        return value


class Match(BaseModel):
    page: int
    text: str


class SearchResponse(BaseModel):
    matches: list[Match]


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")


@app.post("/search", response_model=SearchResponse, summary="搜尋手冊原文")
def search(request: SearchRequest) -> SearchResponse:
    hits = find_evidence(request.question, MANUAL)
    return SearchResponse(matches=[Match(page=page, text=text) for page, text in hits])
