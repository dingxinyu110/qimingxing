"""内存存储：学生、会话、版本、事件。

比赛演示够用；换成 SQLite/Postgres 时只要保持这些函数签名，
engine 和 api 都不用改。
"""

from __future__ import annotations

import threading
import time
import uuid
from typing import Any, Dict, List, Optional

import kb

LOCK = threading.Lock()

STUDENTS: Dict[str, Dict[str, Any]] = {s["id"]: dict(s, created_at=time.time()) for s in kb.STUDENTS}
SESSIONS: Dict[str, Dict[str, Any]] = {}

DIMENSIONS = ["accuracy", "completeness", "specificity", "causality"]
DIMENSION_LABELS = {
    "accuracy": "准确性", "completeness": "完整性",
    "specificity": "具体性", "causality": "因果性",
}


def now() -> float:
    return time.time()


# ---------------------------------------------------------------- 学生


def get_student(student_id: str) -> Optional[Dict[str, Any]]:
    return STUDENTS.get(student_id)


def list_students(class_name: Optional[str] = None) -> List[Dict[str, Any]]:
    items = [s for s in STUDENTS.values() if not class_name or s.get("class_name") == class_name]
    return sorted(items, key=lambda s: s["id"])


def ensure_student(name: str, audience: str = "college", class_name: str = "") -> Dict[str, Any]:
    with LOCK:
        for s in STUDENTS.values():
            if s["name"] == name and s.get("audience") == audience:
                return s
        sid = "s" + uuid.uuid4().hex[:6]
        STUDENTS[sid] = {
            "id": sid, "name": name, "audience": audience,
            "class_name": class_name or "未分班",
            "created_at": now(),
        }
        return STUDENTS[sid]


# ---------------------------------------------------------------- 会话


def create_session(student_id: str, topic_id: str, persona: str = "novice") -> Dict[str, Any]:
    with LOCK:
        sid = uuid.uuid4().hex[:12]
        SESSIONS[sid] = {
            "id": sid,
            "student_id": student_id,
            "topic_id": topic_id,
            "persona": persona,
            "stage": "learn" if (kb.TOPIC_MAP.get(topic_id) or {}).get("lesson") else "explain",
            "created_at": now(),
            "updated_at": now(),
            "versions": [],
            "events": [],
            "rebuttal": None,
            "transfer": None,
            "cascade": None,
            "round": 0,
        }
        return SESSIONS[sid]


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    return SESSIONS.get(session_id)


def set_stage(session: Dict[str, Any], stage: str) -> None:
    with LOCK:
        session["stage"] = stage
        session["updated_at"] = now()


def add_version(session: Dict[str, Any], text: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
    with LOCK:
        version = {
            "n": len(session["versions"]) + 1,
            "text": text,
            "analysis": analysis,
            "ts": now(),
        }
        session["versions"].append(version)
        session["updated_at"] = now()
        return version


def add_event(session: Dict[str, Any], kind: str, value: Any = 1) -> None:
    with LOCK:
        session["events"].append({"kind": kind, "value": value, "ts": now()})


def count_events(session: Dict[str, Any], kind: str) -> int:
    return sum(1 for e in session["events"] if e["kind"] == kind)


# ---------------------------------------------------------------- 统计


def _mean(values: List[float]) -> float:
    return round(sum(values) / len(values), 2) if values else 0.0


def student_profile(student_id: str) -> Dict[str, Any]:
    """雷达图 + 掌握度 + 预警。"""
    sessions = [s for s in SESSIONS.values() if s["student_id"] == student_id]
    versions = [v for s in sessions for v in s["versions"]]

    per_dim: Dict[str, float] = {}
    quality = []
    for version in versions:
        item = version.get("analysis") or {}
        scores = item.get("scores") or {}
        coverage = item.get("coverage", 0)
        if not scores:
            continue
        quality.append({
            "accuracy": 0 if item.get("traps") else (2 if coverage >= .9 else 1),
            "completeness": 2 if coverage >= .9 else (1 if coverage >= .4 else 0),
            "specificity": 2 if scores.get("example", 0) >= 4 else (1 if scores.get("example", 0) >= 2 else 0),
            "causality": 2 if scores.get("logic", 0) >= 4 else (1 if scores.get("logic", 0) >= 2 else 0),
        })
    for dim in DIMENSIONS:
        per_dim[dim] = _mean([item[dim] for item in quality])

    mastery = round(sum(per_dim.values()) / 8, 3)
    stalls = sum(count_events(s, "stall") for s in sessions)
    hesitations = sum(count_events(s, "hesitation") for s in sessions)
    rebuttals = [s["rebuttal"] for s in sessions if s.get("rebuttal")]
    held = sum(1 for r in rebuttals if r.get("stance") == "held")
    wavered = sum(1 for r in rebuttals if r.get("stance") == "wavered")

    transfers = [s["transfer"] for s in sessions if s.get("transfer")]
    memorized = sum(1 for t in transfers if t.get("memorized"))

    risk = "green"
    reasons = []
    if not quality:
        risk = "unrated"
        reasons.append("尚无讲解记录，暂不能判断学习风险")
    elif mastery < 0.45:
        risk = "red"
        reasons.append("综合掌握度低于 45%，有挂科风险")
    elif mastery < 0.6 or stalls >= 3:
        risk = "yellow"
        reasons.append("掌握度偏低或频繁卡壳，需要关注")
    if quality and wavered >= 2:
        risk = "yellow" if risk == "green" else risk
        reasons.append("多次被 AI 的质疑带偏，属于「不自信型」")
    if quality and memorized:
        risk = "red" if risk == "red" else "yellow"
        reasons.append("出现「讲得顺但换个问法就不会」，疑似背题")

    return {
        "student": get_student(student_id),
        "radar": [{"dim": d, "label": DIMENSION_LABELS[d], "score": per_dim[d]} for d in DIMENSIONS],
        "mastery": mastery,
        "sessions": len(sessions),
        "versions": len(versions),
        "stalls": stalls,
        "hesitations": hesitations,
        "rebuttal": {"total": len(rebuttals), "held": held, "wavered": wavered},
        "memorized": memorized,
        "risk": risk,
        "risk_reasons": reasons,
    }


def class_overview(class_name: str) -> Dict[str, Any]:
    rows = []
    for s in list_students(class_name):
        p = student_profile(s["id"])
        rows.append({
            "id": s["id"], "name": s["name"],
            "mastery": p["mastery"], "risk": p["risk"],
            "radar": p["radar"], "sessions": p["sessions"],
            "reasons": p["risk_reasons"],
        })
    red = sum(1 for r in rows if r["risk"] == "red")
    yellow = sum(1 for r in rows if r["risk"] == "yellow")
    return {
        "class_name": class_name,
        "students": sorted(rows, key=lambda r: r["mastery"]),
        "summary": {"total": len(rows), "red": red, "yellow": yellow,
                    "green": sum(1 for r in rows if r["risk"] == "green"),
                    "unrated": sum(1 for r in rows if r["risk"] == "unrated")},
    }


def seed_demo_sessions() -> None:
    """给教师端准备几条真实的历史记录，打开就有数据看。"""
    if SESSIONS:
        return
    demo = [
        ("s1", "math-limit", "novice",
         "极限拆开要两个极限都存在。商的极限要求分母不为零。0/0型可以先约分再算。",
         1),
        ("s2", "math-limit", "novice",
         "极限就是把数代进去算，直接代入就行。",
         3),
        ("s3", "c-ptr", "novice",
         "指针变量里存的是地址，*p 就是取地址，所以 p 和 *p 是一回事。",
         0),
    ]
    for sid, topic_id, persona, text, stalls in demo:
        topic = kb.TOPIC_MAP.get(topic_id)
        if topic is None:      # 课程目录里没有的主题就跳过，别让启动崩掉
            continue
        session = create_session(sid, topic_id, persona)
        import analysis as _analysis

        result = _analysis.analyze(topic, text, persona, stalls=stalls)
        add_version(session, text, result)
        for _ in range(stalls):
            add_event(session, "stall")
        session["stage"] = "done"
