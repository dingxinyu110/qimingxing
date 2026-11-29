"""提交记录与统计（内存版，重启清空）。"""

from __future__ import annotations

import threading
import time
import uuid
from collections import Counter
from typing import Any, Dict, List

LOCK = threading.Lock()
SUBMISSIONS: List[Dict[str, Any]] = []
MAX_KEEP = 500


def add(problem_id: str, verdict: str, ms: int, code: str, user: str = "匿名") -> Dict[str, Any]:
    row = {
        "id": uuid.uuid4().hex[:8],
        "problem_id": problem_id,
        "verdict": verdict,
        "ms": ms,
        "user": user,
        "code_len": len(code),
        "ts": time.time(),
    }
    with LOCK:
        SUBMISSIONS.append(row)
        if len(SUBMISSIONS) > MAX_KEEP:
            del SUBMISSIONS[: len(SUBMISSIONS) - MAX_KEEP]
    return row


def stats() -> Dict[str, Any]:
    with LOCK:
        rows = list(SUBMISSIONS)

    total = len(rows)
    verdicts = Counter(r["verdict"] for r in rows)
    ac = verdicts.get("AC", 0)

    per_problem: Dict[str, Dict[str, int]] = {}
    for r in rows:
        p = per_problem.setdefault(r["problem_id"], {"total": 0, "ac": 0})
        p["total"] += 1
        if r["verdict"] == "AC":
            p["ac"] += 1

    problems = [
        {"problem_id": k, "total": v["total"], "ac": v["ac"],
         "rate": round(v["ac"] / v["total"], 2) if v["total"] else 0}
        for k, v in per_problem.items()
    ]
    problems.sort(key=lambda x: -x["total"])

    return {
        "total": total,
        "ac": ac,
        "ac_rate": round(ac / total, 2) if total else 0,
        "verdicts": dict(verdicts),
        "problems": problems,
        "recent": rows[-20:][::-1],
    }


def clear() -> None:
    with LOCK:
        SUBMISSIONS.clear()
