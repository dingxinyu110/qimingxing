"""翻译功能后端（FastAPI）。

启动：
    cd translate
    uvicorn app:app --reload --port 8000
或：
    python3 app.py
然后打开 http://127.0.0.1:8000
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

import core
import llm

BASE_DIR = Path(__file__).resolve().parent
MAX_CHARS = 8000


def _load_env() -> None:
    """极简 .env 读取，免装 python-dotenv。"""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env()

app = FastAPI(title="小老师 · 翻译", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- 数据模型


class GlossaryItem(BaseModel):
    term: str
    translation: str


class TranslateRequest(BaseModel):
    text: str
    source: str = "auto"          # auto | zh | en | ja | ...
    target: str = "en"
    style: str = "standard"       # standard | casual
    glossary: List[GlossaryItem] = Field(default_factory=list)


class Segment(BaseModel):
    src: str
    dst: str


class TranslateResponse(BaseModel):
    ok: bool = True
    mode: str                    # llm | mock
    detected: str
    target: str
    style: str
    segments: List[Segment]
    full: str
    elapsed_ms: int


# ---------------------------------------------------------------- 接口


@app.get("/api/health")
def health():
    key, base, model = llm.config()
    return {
        "ok": True,
        "mode": "mock" if not key else "llm",
        "model": model,
        "base_url": base,
        "note": "未配置 API Key，当前为演示模式" if not key else "已连接模型",
    }


@app.get("/api/languages")
def languages():
    return {
        "languages": [{"code": k, "name": v} for k, v in core.LANGUAGES.items()],
        "styles": [
            {"code": k, "label": v["label"]} for k, v in core.STYLES.items()
        ],
    }


@app.post("/api/translate", response_model=TranslateResponse)
def translate(req: TranslateRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="文本为空")
    if len(text) > MAX_CHARS:
        raise HTTPException(status_code=400, detail=f"文本过长，最多 {MAX_CHARS} 字")
    if req.target not in core.LANGUAGES:
        raise HTTPException(status_code=400, detail=f"不支持的目标语言：{req.target}")
    if req.style not in core.STYLES:
        raise HTTPException(status_code=400, detail=f"不支持的风格：{req.style}")
    if req.source != "auto" and req.source not in core.LANGUAGES:
        raise HTTPException(status_code=400, detail=f"不支持的源语言：{req.source}")

    started = time.perf_counter()

    detected = core.detect_language(text) if req.source == "auto" else req.source
    segments = core.split_sentences(text)
    if not segments:
        raise HTTPException(status_code=400, detail="没有可翻译的句子")

    glossary = [(g.term.strip(), g.translation.strip()) for g in req.glossary if g.term.strip()]

    try:
        if llm.is_mock():
            translations, mode = llm.mock_translate(segments, req.target, req.style, detected)
        else:
            messages = core.build_messages(segments, detected, req.target, req.style, glossary)
            raw = llm.chat(messages)
            translations = core.parse_translations(raw, len(segments))
            mode = "llm"
    except llm.LLMError as exc:
        raise HTTPException(status_code=502, detail=f"翻译服务出错：{exc}") from exc

    joiner = "" if req.target in ("zh", "ja") else " "
    full = joiner.join(t for t in translations if t)

    return TranslateResponse(
        mode=mode,
        detected=detected,
        target=req.target,
        style=req.style,
        segments=core.make_segments(segments, translations),
        full=full,
        elapsed_ms=int((time.perf_counter() - started) * 1000),
    )


# ---------------------------------------------------------------- 静态页面


@app.get("/")
def index():
    file = BASE_DIR / "static" / "index.html"
    if not file.exists():
        return JSONResponse({"error": "static/index.html 不存在"}, status_code=500)
    return FileResponse(file)


def main():
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
