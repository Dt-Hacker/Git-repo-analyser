from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .ai import summarize_file
from .scanner import analyze_repository


app = FastAPI(title="Repository Structure Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    path: str


class SummarizeRequest(BaseModel):
    path: str


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
def analyze(request: AnalyzeRequest) -> dict:
    repo_path = Path(request.path).expanduser().resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        raise HTTPException(status_code=400, detail="Path must be an existing directory.")
    return analyze_repository(repo_path)


@app.post("/api/summarize")
async def summarize(request: SummarizeRequest) -> dict[str, str]:
    file_path = Path(request.path).expanduser().resolve()
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=400, detail="Path must be an existing file.")
    return {"summary": await summarize_file(file_path)}
