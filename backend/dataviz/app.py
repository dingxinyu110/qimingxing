"""数据可视化服务：上传文档 → 解析表格 → 自动出图。

启动：
    cd dataviz
    pip install -r requirements.txt
    python3 app.py          # http://127.0.0.1:8200
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import analyze
import ingest

BASE_DIR = Path(__file__).resolve().parent
MAX_DATASETS = 20
TTL_SECONDS = 2 * 3600

app = FastAPI(title="小老师 · 数据可视化", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# dataset_id -> {"dataset": {...}, "frames": {sheet: DataFrame}, "ts": float}
STORE: Dict[str, dict] = {}


class ChartRequest(BaseModel):
    id: str
    sheet: str
    dim: str = ""
    metrics: List[str] = Field(default_factory=list)
    agg: str = "sum"
    chart_type: str = "bar"
    top_n: int = 12


def _prune() -> None:
    now = time.time()
    for key in [k for k, v in STORE.items() if now - v["ts"] > TTL_SECONDS]:
        STORE.pop(key, None)
    while len(STORE) > MAX_DATASETS:
        oldest = min(STORE.items(), key=lambda kv: kv[1]["ts"])[0]
        STORE.pop(oldest, None)


def _get(dataset_id: str) -> dict:
    entry = STORE.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="数据已过期，请重新上传文件")
    return entry


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/dataviz/health")
def health():
    return {
        "ok": True,
        "datasets": len(STORE),
        "supported": sorted(ingest.SUPPORTED),
        "max_mb": ingest.MAX_SIZE // (1024 * 1024),
    }


@app.post("/api/dataviz/upload")
async def upload(file: UploadFile = File(...)):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="文件是空的")

    name = file.filename or "upload"
    try:
        frames = ingest.load_frames(name, data)
        dataset = ingest.load(name, data, frames)
    except ingest.IngestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _prune()
    STORE[dataset["id"]] = {"dataset": dataset, "frames": frames, "ts": time.time()}

    default_sheet = analyze.pick_default_sheet(dataset["sheets"])
    rec = analyze.suggest(frames[default_sheet])
    return {"dataset": dataset, "suggest": rec, "default_sheet": default_sheet}


@app.post("/api/dataviz/suggest")
def suggest(req: ChartRequest):
    entry = _get(req.id)
    df = entry["frames"].get(req.sheet)
    if df is None:
        raise HTTPException(status_code=400, detail=f"找不到工作表：{req.sheet}")
    return analyze.suggest(df)


@app.post("/api/dataviz/chart")
def chart(req: ChartRequest):
    entry = _get(req.id)
    df = entry["frames"].get(req.sheet)
    if df is None:
        raise HTTPException(status_code=400, detail=f"找不到工作表：{req.sheet}")

    try:
        if req.chart_type == "scatter":
            if len(req.metrics) < 2:
                raise ValueError("散点图需要选择两个数值列（X 和 Y）")
            payload = analyze.build_scatter(df, req.metrics[0], req.metrics[1])
        else:
            if not req.dim:
                raise ValueError("请选择用作横轴的维度列")
            payload = analyze.build_chart(
                df, req.dim, req.metrics, req.agg, req.chart_type, max(3, min(req.top_n, 30))
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    payload["sheet"] = req.sheet
    payload["chart_label"] = analyze.CHART_LABELS.get(req.chart_type, req.chart_type)
    return payload


def main():
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8200, reload=False)


if __name__ == "__main__":
    main()
