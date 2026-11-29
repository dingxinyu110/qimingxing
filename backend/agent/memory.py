"""记忆层：SQLite 保存对话、画像、题目评分依据和评分历史。

messages  工作记忆的落盘（历史对话）
facts     情景记忆（学生画像：薄弱点、习惯、目标）
sessions  活跃会话（可选，用来做"最近聊过什么"）
"""

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "agent.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_msg_session ON messages(session_id);

CREATE TABLE IF NOT EXISTS facts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    TEXT NOT NULL,
    key        TEXT NOT NULL,
    value      TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fact_user ON facts(user_id);

CREATE TABLE IF NOT EXISTS rubrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    data TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rubric_user ON rubrics(user_id);

CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    rubric_id INTEGER NOT NULL,
    answer TEXT NOT NULL,
    result TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_score_rubric_user ON scores(rubric_id, user_id);
"""


@contextmanager
def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init() -> None:
    with _conn() as conn:
        conn.executescript(SCHEMA)


def add_message(session_id: str, role: str, content: str) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT INTO messages(session_id, role, content, created_at) VALUES (?,?,?,?)",
            (session_id, role, content, time.time()),
        )


def history(session_id: str, limit: int = 12) -> list[dict]:
    """取最近 limit 条，按时间正序返回，直接能喂给模型。"""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def save_fact(user_id: str, key: str, value: str) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT INTO facts(user_id, key, value, created_at) VALUES (?,?,?,?)",
            (user_id, key, value, time.time()),
        )


def facts(user_id: str, limit: int = 8) -> list[str]:
    """取最近的事实，拼成"薄弱点：指针"这种一行一条，塞进 system。"""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT key, value FROM facts WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [f"{r['key']}：{r['value']}" for r in reversed(rows)]


def clear(session_id: str) -> None:
    with _conn() as conn:
        conn.execute("DELETE FROM messages WHERE session_id=?", (session_id,))


def save_rubric(user_id: str, data: dict) -> dict:
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO rubrics(user_id, data, created_at) VALUES (?,?,?)",
            (user_id, json.dumps(data, ensure_ascii=False), time.time()),
        )
        return {"id": cur.lastrowid, **data}


def rubrics(user_id: str) -> list[dict]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT id, data FROM rubrics WHERE user_id=? ORDER BY id DESC", (user_id,)
        ).fetchall()
    return [{"id": row["id"], **json.loads(row["data"])} for row in rows]


def rubric(user_id: str, rubric_id: int) -> dict | None:
    with _conn() as conn:
        row = conn.execute(
            "SELECT id, data FROM rubrics WHERE id=? AND user_id=?", (rubric_id, user_id)
        ).fetchone()
    return {"id": row["id"], **json.loads(row["data"])} if row else None


def save_score(user_id: str, rubric_id: int, answer: str, result: dict) -> dict:
    now = time.time()
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO scores(user_id, rubric_id, answer, result, created_at) VALUES (?,?,?,?,?)",
            (user_id, rubric_id, answer, json.dumps(result, ensure_ascii=False), now),
        )
    return {"id": cur.lastrowid, "created_at": now, "answer": answer, **result}


def score_history(user_id: str, rubric_id: int, limit: int = 20) -> list[dict]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT id, answer, result, created_at FROM scores WHERE user_id=? AND rubric_id=? "
            "ORDER BY id DESC LIMIT ?", (user_id, rubric_id, limit)
        ).fetchall()
    return [{"id": row["id"], "created_at": row["created_at"], "answer": row["answer"],
             **json.loads(row["result"])} for row in reversed(rows)]


def knowledge_history(user_id: str, knowledge: str, limit: int = 40) -> list[dict]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT s.id, s.answer, s.result, s.created_at, r.data FROM scores s "
            "JOIN rubrics r ON r.id=s.rubric_id WHERE s.user_id=? AND r.user_id=? "
            "ORDER BY s.id DESC LIMIT 200", (user_id, user_id)
        ).fetchall()
    matches = [{"id": row["id"], "created_at": row["created_at"], "answer": row["answer"],
                "question": json.loads(row["data"])["question"], **json.loads(row["result"])}
               for row in rows if json.loads(row["data"])["knowledge"] == knowledge][:limit]
    return list(reversed(matches))
