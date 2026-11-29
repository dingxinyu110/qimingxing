"""在线评测（PTA 风格）后端。

    cd judge
    python3 app.py        # http://127.0.0.1:8400
"""

from __future__ import annotations

import threading
import time
import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import problems as pb
import runner
import jstore as store

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="小老师 · 在线评测", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

JUDGE_LOCK = threading.Lock()     # 一次只跑一个，避免把机器打满
SELFCHECK_CACHE: Dict[str, Any] = {"ts": 0, "data": None}
SELFCHECK_TTL = 600


PUBLIC_JUDGE = os.getenv("JUDGE_PUBLIC", "0") == "1"
SANDBOX_READY = os.getenv("JUDGE_SANDBOX", "0") == "1"

class SubmitRequest(BaseModel):
    problem_id: str
    code: str = ""
    user: str = "匿名"


class SelfCheckRequest(BaseModel):
    use_cache: bool = True


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/judge/health")
def health():
    return {"ok": True, "problems": len(pb.PROBLEMS), "submissions": len(store.SUBMISSIONS)}


@app.get("/api/judge/problems")
def list_problems():
    s = store.stats()
    by = {p["problem_id"]: p for p in s["problems"]}
    items = pb.list_problems()
    for it in items:
        st = by.get(it["id"], {})
        it["attempts"] = st.get("total", 0)
        it["ac"] = st.get("ac", 0)
        it["rate"] = st.get("rate", 0)
    return {"problems": items}


@app.get("/api/judge/problem/{problem_id}")
def get_problem(problem_id: str):
    p = pb.get_problem(problem_id)
    if not p:
        raise HTTPException(status_code=404, detail="没有这道题")
    return p


@app.post("/api/judge/submit")
def submit(req: SubmitRequest):
    if not PUBLIC_JUDGE or not SANDBOX_READY:
        raise HTTPException(status_code=503, detail="在线判题未启用。需同时设置 JUDGE_PUBLIC=1 和 JUDGE_SANDBOX=1，并在隔离沙箱中运行。")
    problem = pb.PROBLEM_MAP.get(req.problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail="没有这道题")
    if len(req.code) > 20000:
        raise HTTPException(status_code=400, detail="代码太长（上限 20000 字符）")

    started = time.time()
    with JUDGE_LOCK:
        result = runner.judge(req.code, problem["tests"])
    elapsed = int((time.time() - started) * 1000)

    row = store.add(req.problem_id, result["verdict"], result["total_ms"], req.code, req.user or "匿名")

    return {
        "submission_id": row["id"],
        "verdict": result["verdict"],
        "cases": result["cases"],
        "compile_log": result["compile_log"],
        "total_ms": result["total_ms"],
        "elapsed_ms": elapsed,
        "passed": sum(1 for c in result["cases"] if c["status"] == "AC"),
        "total": len(result["cases"]),
    }


@app.get("/api/judge/stats")
def stats():
    return store.stats()


@app.post("/api/judge/selfcheck")
def selfcheck(req: SelfCheckRequest):
    """用每道题的参考答案跑一遍测试数据——评测机自己先过一遍。"""
    now = time.time()
    if req.use_cache and SELFCHECK_CACHE["data"] and now - SELFCHECK_CACHE["ts"] < SELFCHECK_TTL:
        return SELFCHECK_CACHE["data"]

    results = []
    with JUDGE_LOCK:
        for p in pb.PROBLEMS:
            res = runner.judge(p["reference"], p["tests"])
            results.append({
                "problem_id": p["id"],
                "title": p["title"],
                "ok": res["verdict"] == "AC",
                "verdict": res["verdict"],
                "passed": sum(1 for c in res["cases"] if c["status"] == "AC"),
                "total": len(res["cases"]),
                "ms": res["total_ms"],
            })

    data = {
        "ok": all(r["ok"] for r in results),
        "checked_at": now,
        "problems": results,
        "summary": f"{sum(1 for r in results if r['ok'])}/{len(results)} 道题的参考答案通过全部测试点",
    }
    SELFCHECK_CACHE.update({"ts": now, "data": data})
    return data


def main():
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8400, reload=False)


if __name__ == "__main__":
    main()
