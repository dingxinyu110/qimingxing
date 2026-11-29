"""文字转语音 + 变声（FastAPI）。

启动：
    cd voice
    pip install -r requirements.txt
    python3 app.py          # http://127.0.0.1:8100
"""

from __future__ import annotations

import time
import uuid
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import effects
import presets
import tts

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "output"
OUT_DIR.mkdir(exist_ok=True)

MAX_FILES = 120
MAX_AGE_SECONDS = 3600

app = FastAPI(title="小老师 · 变声", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)
app.mount("/audio", StaticFiles(directory=str(OUT_DIR)), name="audio")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@lru_cache(maxsize=1)
def _voices() -> tuple:
    return tuple(tts.list_voices())


class SynthRequest(BaseModel):
    text: str
    voice: str = tts.DEFAULT_VOICE
    preset: str = "original"
    speed: float = 1.0


def _cleanup() -> None:
    now = time.time()
    files = sorted(OUT_DIR.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    for i, f in enumerate(files):
        try:
            if i >= MAX_FILES or now - f.stat().st_mtime > MAX_AGE_SECONDS:
                f.unlink()
        except OSError:
            pass


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/voice/health")
def health():
    return {
        "ok": True,
        "engine": "say" if tts.engine_available() else "none",
        "varipitch": "librosa" if effects.HAS_LIBROSA else "wsola",
        "voices": len(_voices()),
        "note": "变调保持语速不变（WSOLA），无需任何外部音频依赖",
    }


@app.get("/api/voice/voices")
def voices():
    return {"voices": list(_voices())}


@app.get("/api/voice/presets")
def preset_list():
    return {"presets": presets.PRESETS}


@app.post("/api/voice/synthesize")
def synthesize(req: SynthRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="文本为空")
    if len(text) > tts.MAX_CHARS:
        raise HTTPException(status_code=400, detail=f"文本过长，最多 {tts.MAX_CHARS} 字")

    preset = presets.PRESET_MAP.get(req.preset)
    if not preset:
        raise HTTPException(status_code=400, detail=f"未知的变声预设：{req.preset}")

    available = {v["id"] for v in _voices()}
    voice = req.voice if req.voice in available else tts.DEFAULT_VOICE

    speed = max(0.6, min(1.5, float(req.speed or 1.0)))

    started = time.perf_counter()
    try:
        audio, sr = tts.synthesize(text, voice, speed)
    except tts.TTSError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    processed = effects.apply_preset(audio, sr, preset)
    wav_bytes = effects.to_wav_bytes(processed, sr)

    name = f"{uuid.uuid4().hex}.wav"
    (OUT_DIR / name).write_bytes(wav_bytes)
    _cleanup()

    return {
        "ok": True,
        "url": f"audio/{name}",  # 相对地址：独立跑和挂在 /voice 下都能用
        "voice": voice,
        "preset": preset["id"],
        "preset_label": preset["label"],
        "duration_ms": int(len(processed) / sr * 1000),
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
        "size": len(wav_bytes),
        "varipitch": "librosa" if effects.HAS_LIBROSA else "wsola",
    }


def main():
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8100, reload=False)


if __name__ == "__main__":
    main()
