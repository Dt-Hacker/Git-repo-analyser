import hashlib
import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv


load_dotenv()

CACHE_DIR = Path(".cache")
CACHE_FILE = CACHE_DIR / "summaries.json"
MAX_CHARS = 12000


async def summarize_file(file_path: Path) -> str:
    content = file_path.read_text(encoding="utf-8", errors="ignore")[:MAX_CHARS]
    cache_key = _cache_key(file_path, content)
    cache = _read_cache()
    if cache_key in cache:
        return cache[cache_key]

    prompt = (
        "Explain what this code does in 3 simple sentences. "
        "Mention the file's likely responsibility and any important dependencies.\n\n"
        f"File: {file_path.name}\n\n{content}"
    )

    if os.getenv("OPENAI_API_KEY"):
        summary = await _summarize_openai(prompt)
    elif os.getenv("GEMINI_API_KEY"):
        summary = await _summarize_gemini(prompt)
    else:
        summary = "No AI API key is configured. Add OPENAI_API_KEY or GEMINI_API_KEY to backend/.env."

    cache[cache_key] = summary
    _write_cache(cache)
    return summary


async def _summarize_openai(prompt: str) -> str:
    api_key = os.environ["OPENAI_API_KEY"]
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "You explain code clearly and briefly."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
        )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


async def _summarize_gemini(prompt: str) -> str:
    api_key = os.environ["GEMINI_API_KEY"]
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            url,
            params={"key": api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
        )
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def _cache_key(file_path: Path, content: str) -> str:
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return f"{file_path}:{digest}"


def _read_cache() -> dict[str, str]:
    if not CACHE_FILE.exists():
        return {}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _write_cache(cache: dict[str, str]) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, indent=2), encoding="utf-8")
