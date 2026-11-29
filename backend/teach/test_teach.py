"""教学引擎冒烟测试：python3 -m pytest test_teach.py -q"""

import pytest
from fastapi.testclient import TestClient

import analysis
import kb
from app import app

client = TestClient(app)


def start(topic_id="math-limit", persona="novice", student="s1"):
    r = client.post("/api/teach/session", json={
        "topic_id": topic_id, "persona": persona, "student_id": student,
    })
    assert r.status_code == 200, r.text
    return r.json()["session"]["id"]


def ready(topic_id="math-limit", student="s1"):
    """建会话并通过学习自测，进入讲解环节。"""
    data = client.post("/api/teach/session", json={"topic_id": topic_id, "student_id": student}).json()
    sid = data["session"]["id"]
    lesson = data["topic"].get("lesson")
    if lesson:
        answers = [c["answer"] for c in lesson["check"]]
        r = client.post("/api/teach/turn", json={"session_id": sid, "action": "learn_check", "answers": answers})
        assert r.status_code == 200, r.text
        assert r.json()["stage"] == "explain"
    return sid


def turn(sid, action, **kw):
    r = client.post("/api/teach/turn", json={"session_id": sid, "action": action, **kw})
    return r


# ---------------------------------------------------------------- 分析引擎


def test_good_explanation_scores_high():
    topic = kb.TOPIC_MAP["math-limit"]
    text = "拆开的前提是两个极限都存在。商的极限要求分母不为零。0/0型要先约分或者有理化再算。"
    r = analysis.analyze(topic, text)
    assert r["coverage"] == 1.0
    assert r["verdict"] == "correct"
    assert r["scores"]["concept"] >= 4.5


def test_trap_is_detected():
    topic = kb.TOPIC_MAP["math-limit"]
    r = analysis.analyze(topic, "极限就是直接把数代进去算，直接代入就行了。")
    assert r["verdict"] == "wrong"
    assert any(g["type"] == "CONCEPT_CONFUSION" for g in r["gaps"])
    assert any(s["status"] == "wrong" for s in r["steps"])


def test_missing_steps_are_listed():
    topic = kb.TOPIC_MAP["math-limit"]
    r = analysis.analyze(topic, "极限要两个极限都存在才能拆。")
    assert any(s["status"] == "missing" for s in r["steps"])
    assert any(g["type"] == "STEP_MISSING" for g in r["gaps"])


def test_counterexample_generated():
    topic = kb.TOPIC_MAP["math-limit"]
    r = analysis.analyze(topic, "极限就是直接代入。")
    assert r["counterexample"]["question"]
    assert r["counterexample"]["scenario"]


def test_rebuttal_wavered_vs_held():
    topic = kb.TOPIC_MAP["math-limit"]
    waver = analysis.judge_rebuttal(topic, "你说得对，可能是我错了。")
    held = analysis.judge_rebuttal(topic, "教材定义里写了分母极限不为零，所以我还是原来的说法。")
    assert waver["stance"] == "wavered"
    assert held["stance"] == "held"


def test_transfer_memorized_flag():
    topic = kb.TOPIC_MAP["math-limit"]
    weak = analysis.judge_transfer(topic, {"retell": "就是算极限", "judge": True, "solve": "A"},
                                   {"concept": 4.5})
    assert weak["passed"] <= 1
    assert weak["memorized"] is True


# ---------------------------------------------------------------- 接口流程


def test_learn_required_before_explain():
    sid = start()
    r = client.post("/api/teach/turn", json={"session_id": sid, "action": "explain", "text": "我直接讲"})
    assert r.status_code == 400
    assert "知识卡" in r.json()["detail"]


def test_lesson_check_wrong_blocks():
    data = client.post("/api/teach/session", json={"topic_id": "math-limit", "student_id": "s1"}).json()
    sid = data["session"]["id"]
    check = data["topic"]["lesson"]["check"]
    wrong = ["Z" for _ in check]
    r = client.post("/api/teach/turn", json={"session_id": sid, "action": "learn_check", "answers": wrong})
    assert r.json()["stage"] == "learn"


def test_c_course_available():
    topics = client.get("/api/teach/topics?audience=college").json()["topics"]
    assert any(t["course"] == "C 语言" for t in topics)
    data = client.post("/api/teach/session", json={"topic_id": "c-array", "student_id": "s1"}).json()
    assert data["topic"]["lesson"]["points"]


def test_topics_endpoint():
    r = client.get("/api/teach/topics?audience=college")
    assert r.status_code == 200
    assert len(r.json()["topics"]) >= 3


def test_full_flow():
    sid = ready()

    r1 = turn(sid, "explain", text="拆开的前提是两个极限都存在。商的极限要求分母不为零。")
    assert r1.status_code == 200, r1.text
    body = r1.json()
    assert body["stage"] == "rebuttal"
    assert body["artifacts"]["analysis"]["steps"]

    r2 = turn(sid, "rebuttal", text="教材原话写了分母极限不为零，所以我坚持。")
    assert r2.json()["stage"] == "revise"
    assert r2.json()["artifacts"]["rebuttal"]["stance"] == "held"

    r3 = turn(sid, "explain", text="拆开的前提是两个极限都存在。商的极限要求分母不为零，"
                                   "0/0型要先约分或者有理化再算，例如 (x²-4)/(x-2) 要约分。")
    body3 = r3.json()
    assert body3["stage"] == "transfer"
    assert body3["artifacts"]["diff"]["added"] > 0

    r4 = turn(sid, "transfer", answers={
        "retell": "因为分母趋近0会变成未定式，所以要先化简再算",
        "judge": False,
        "solve": "C",
    })
    body4 = r4.json()
    assert body4["stage"] in ("cascade", "done")
    assert body4["artifacts"]["transfer"]["passed"] >= 2

    if body4["stage"] == "cascade":
        r5 = turn(sid, "cascade_done")
        assert r5.json()["stage"] == "done"
        assert "report" in r5.json()["artifacts"]


def test_wrong_stage_rejected():
    sid = start()
    r = turn(sid, "transfer", answers={})
    assert r.status_code == 400


def test_empty_explanation_rejected():
    sid = ready()
    r = turn(sid, "explain", text="   ")
    assert r.status_code == 400


def test_report_and_risk():
    sid = ready()
    turn(sid, "explain", text="极限就是直接代入。")
    r = client.get(f"/api/teach/report/{sid}")
    assert r.status_code == 200
    body = r.json()
    assert len(body["profile"]["radar"]) == 4
    assert body["profile"]["risk"] in ("red", "yellow", "green")


def test_class_overview():
    r = client.get("/api/teach/class/人工智能 2502")
    assert r.status_code == 200
    body = r.json()
    assert body["summary"]["total"] >= 1
    assert all("radar" in s for s in body["students"])


def test_kb_import():
    payload = {
        "topics": [{
            "id": "net-tcp", "course": "计算机网络", "title": "TCP 三次握手",
            "summary": "同步双方序列号，确认收发能力。",
            "keypoints": [{"id": "k1", "text": "三次握手为了同步序列号", "kw": ["序列号", "同步"]}],
            "traps": [{"pattern": r"四次", "desc": "握手是三次，不是四次。"}],
            "transfer": {
                "retell": {"prompt": "讲讲为什么是三次", "kw": ["序列号", "确认"]},
                "judge": {"prompt": "判断：TCP 建立连接需要三次握手。", "answer": True, "why": "标准流程。"},
                "solve": {"stem": "TCP 建立连接几次握手", "options": ["2", "3", "4", "5"], "answer": "B", "why": "三次握手。"},
            },
            "rebuttal": {"claim": "三次握手", "challenge": "两次不够吗？", "hint": "还要同步序列号。"},
        }],
        "questions": [{"id": "nq1", "topic_id": "net-tcp", "stem": "TCP 握手次数", "answer": "B"}],
    }
    r = client.post("/api/teach/kb/import", json=payload)
    assert r.status_code == 200
    assert r.json()["topics"] == 1
    r2 = client.post("/api/teach/session", json={"topic_id": "net-tcp", "student_id": "s1"})
    assert r2.status_code == 200
