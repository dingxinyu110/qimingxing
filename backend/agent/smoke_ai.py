"""Run authenticated AI smoke checks with an existing student account.

Set SMOKE_ACCOUNT and SMOKE_PASSWORD, then run:
    python backend/agent/smoke_ai.py [base_url]
No credential or model response text is written to the report.
"""
import json
import os
import sys
import time
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080").rstrip("/")
account = os.getenv("SMOKE_ACCOUNT", "")
password = os.getenv("SMOKE_PASSWORD", "")
if not account or not password:
    sys.exit("请先设置 SMOKE_ACCOUNT 和 SMOKE_PASSWORD（已有学生账号）。")
client = build_opener(HTTPCookieProcessor(CookieJar()))


def call(path, payload=None, form=False):
    body = None if payload is None else (urlencode(payload).encode() if form else json.dumps(payload, ensure_ascii=False).encode())
    headers = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json"}
    request = Request(base + path, data=body, headers=headers)
    try:
        with client.open(request, timeout=60) as response:
            return response.status, json.loads(response.read().decode())
    except HTTPError as error:
        try:
            data = json.loads(error.read().decode())
        except (ValueError, UnicodeDecodeError):
            data = {}
        return error.code, data


checks = []


def check(name, path, payload, expected=200):
    started = time.perf_counter()
    try:
        status, data = call(path, payload)
        error = "" if status == expected else str(data.get("error") or data.get("detail") or "请求失败")[:200]
    except (URLError, TimeoutError) as exc:
        status, error = None, str(exc)[:200]
    checks.append({"name": name, "status": status, "ms": round((time.perf_counter() - started) * 1000), "ok": status == expected, "error": error})


check("unauthorized", "/agent/api/diagnose", {"question": "什么是指针？", "knowledge": "C语言指针", "standard_answer": "指针保存地址。", "student_answer": "指针保存地址。"}, 401)
status, data = call("/api/auth/login", {"account": account, "password": password}, form=True)
if status != 200:
    sys.exit("登录失败：请检查 SMOKE_ACCOUNT / SMOKE_PASSWORD；不会自动创建账号。")
check("profile", "/api/profile", None)
check("diagnose", "/agent/api/diagnose", {"user_id": account, "question": "什么是指针？", "knowledge": "C语言指针", "standard_answer": "指针保存对象地址并可解引用。", "student_answer": "指针保存地址。"})
check("score", "/agent/api/assess-topic", {"user_id": account, "topic_id": "c-ptr", "student_answer": "指针保存对象地址，可以用解引用访问对象。"})
check("teach-turn", "/agent/api/teach-turn", {"user_id": account, "topic_id": "c-ptr", "student_explanation": "指针保存对象地址。", "suggested_question": "为什么能访问对象？", "recent_explanations": []})

report = {"base": base, "checks": checks}
path = Path(__file__).with_name("smoke_report.json")
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(0 if all(item["ok"] for item in checks) else 1)
