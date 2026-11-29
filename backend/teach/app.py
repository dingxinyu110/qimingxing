"""「小老师」教学引擎（FastAPI）。

    cd teach
    python3 app.py        # http://127.0.0.1:8300
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import engine
import kb
import store

BASE_DIR = Path(__file__).resolve().parent

@asynccontextmanager
async def lifespan(_app):
    store.seed_demo_sessions()
    yield


app = FastAPI(title="小老师 · 教学引擎", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


class SessionRequest(BaseModel):
    topic_id: str
    persona: str = "novice"          # novice（零基础）| advanced（有基础）
    student_id: Optional[str] = None
    name: str = ""
    audience: str = "college"        # college
    class_name: str = ""


class TurnRequest(BaseModel):
    session_id: str
    action: str
    text: str = ""
    answers: Any = Field(default_factory=dict)   # 三关是 dict，课测是 list
    ms: int = 0


class ImportRequest(BaseModel):
    topics: List[Dict[str, Any]] = Field(default_factory=list)
    questions: List[Dict[str, Any]] = Field(default_factory=list)


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/teacher")
def teacher():
    return FileResponse(BASE_DIR / "static" / "teacher.html")


@app.get("/api/teach/health")
def health():
    return {"ok": True, "topics": len(kb.TOPICS), "students": len(store.STUDENTS),
            "sessions": len(store.SESSIONS)}


@app.get("/api/teach/topics")
def topics(audience: Optional[str] = None):
    return {"topics": kb.topics_for(audience)}


@app.get("/api/teach/students")
def students(audience: Optional[str] = None, class_name: Optional[str] = None):
    items = [s for s in store.list_students(class_name) if not audience or s["audience"] == audience]
    return {"students": items}


@app.post("/api/teach/session")
def create_session(req: SessionRequest):
    topic = kb.TOPIC_MAP.get(req.topic_id)
    if not topic:
        raise HTTPException(status_code=400, detail=f"没有这个知识点：{req.topic_id}")

    student = store.get_student(req.student_id) if req.student_id else None
    if student is None:
        if not req.name:
            raise HTTPException(status_code=400, detail="请先选择学生或填写名字")
        student = store.ensure_student(req.name, req.audience, req.class_name)

    session = store.create_session(student["id"], req.topic_id, req.persona)
    opening = engine.opening(session, topic)

    return {
        "session": {"id": session["id"], "stage": session["stage"], "persona": req.persona},
        "student": student,
        "topic": {"id": topic["id"], "title": topic["title"], "course": topic["course"],
                  "summary": topic["summary"], "audience": topic["audience"],
                  "lesson": topic.get("lesson")},
        "opening": opening,
    }


@app.post("/api/teach/turn")
def turn(req: TurnRequest):
    session = store.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在或已过期，请重新开始")

    payload = {"text": req.text, "answers": req.answers, "ms": req.ms}
    try:
        result = engine.turn(session, req.action, payload)
    except engine.TeachError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"session_id": session["id"], "stage": result["stage"],
            "message": result["message"], "artifacts": result.get("artifacts", {})}


@app.get("/api/teach/session/{session_id}")
def session_detail(session_id: str):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    topic = kb.TOPIC_MAP[session["topic_id"]]
    return {
        "session": {k: session[k] for k in ("id", "stage", "persona", "topic_id", "student_id")},
        "topic": {"id": topic["id"], "title": topic["title"], "course": topic["course"]},
        "versions": [{"n": v["n"], "text": v["text"], "ts": v["ts"]} for v in session["versions"]],
    }


@app.get("/api/teach/report/{session_id}")
def report(session_id: str):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    profile = store.student_profile(session["student_id"])
    gaps = [g for v in session["versions"] for g in (v["analysis"] or {}).get("gaps", [])]
    return {"profile": profile, "session": {"id": session["id"], "stage": session["stage"]}, "gaps": gaps}


@app.get("/api/teach/class/{class_name}")
def class_view(class_name: str):
    return store.class_overview(class_name)


@app.post("/api/teach/kb/import")
def import_kb(req: ImportRequest):
    """把学校自己的题库灌进来（JSON）。字段不全的记录会被跳过。"""
    added_topic = added_q = 0

    for t in req.topics:
        if not all(k in t for k in ("id", "title", "keypoints", "traps", "transfer")):
            continue
        t.setdefault("audience", "college")
        t.setdefault("course", "校本课程")
        t.setdefault("summary", "")
        kb.TOPIC_MAP[t["id"]] = t
        kb.TOPICS.append(t)
        added_topic += 1

    for q in req.questions:
        if not all(k in q for k in ("id", "topic_id", "stem", "answer")):
            continue
        q.setdefault("year", 0)
        q.setdefault("type", "选择")
        q.setdefault("options", [])
        kb.EXAMS.append(q)
        added_q += 1

    return {"ok": True, "topics": added_topic, "questions": added_q}


# 挂到 gateway 子应用时不会触发 lifespan，这里在导入时就准备好演示数据
store.seed_demo_sessions()


def main():
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8300, reload=False)


if __name__ == "__main__":
    main()
