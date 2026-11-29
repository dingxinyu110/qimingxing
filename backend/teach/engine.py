"""教学状态机：把「讲解 → 异议 → 修改 → 跨表达 → 漏洞连锁 → 报告」串起来。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import analysis
import diffing
import kb
import store

STAGES = ["learn", "explain", "rebuttal", "revise", "transfer", "cascade", "done"]


class TeachError(Exception):
    pass


# ---------------------------------------------------------------- 文案


def _t(session: Dict[str, Any], college: str, kid: str) -> str:
    return college


def opening(session: Dict[str, Any], topic: Dict[str, Any]) -> Dict[str, Any]:
    if topic.get("lesson"):
        return {
            "stage": "learn",
            "role": "先学后教",
            "message": _t(session,
                          f"先别急着讲。先把「{topic['title']}」的知识卡看一遍（约 3 分钟），"
                          "两道自测全对，才能进入讲解环节。",
                          f"先看三分钟，再当小老师讲「{topic['title']}」，好不好？"),
            "hint": "学完点「我学完了，开始讲」。",
        }

    persona = session["persona"]
    if persona == "advanced":
        role = _t(session, "我学过这门课，但有些地方也没想透", "我学过一点点，可能有些地方会搞混")
    else:
        role = _t(session, "我完全没学过这块", "我完全没学过，你要讲给我听")

    return {
        "stage": "explain",
        "role": role,
        "message": _t(
            session,
            f"今天学的是「{topic['title']}」。{role}，所以你要把 {topic['summary'][:40]}… 讲给我听，"
            f"讲到我能自己复述为止。",
            f"今天学「{topic['title']}」。{role}，你当小老师讲给我听，好吗？",
        ),
        "hint": _t(session,
                   "提示：不用写公式，用两三句话说清「为什么」和「什么时候不成立」。",
                   "提示：用你自己的话讲，想到什么说什么。"),
    }


def _praise_line(result: Dict[str, Any]) -> str:
    return result.get("praise") or "先说说你的想法。"


# ---------------------------------------------------------------- 讲解


def handle_lesson_check(session: Dict[str, Any], answers: List[str]) -> Dict[str, Any]:
    topic = kb.TOPIC_MAP[session["topic_id"]]
    checks = (topic.get("lesson") or {}).get("check") or []
    if not checks:
        store.set_stage(session, "explain")
        return {"stage": "explain", "message": "这一章没有自测，直接开始讲。", "artifacts": {}}

    results = []
    for idx, c in enumerate(checks):
        got = str(answers[idx] if idx < len(answers) else "").strip()
        if c.get("options"):
            ok = got[:1].upper() == str(c["answer"]).upper()
        else:
            ok = got == c["answer"] or (got == "对" and c["answer"] == "正确") or (got == "错" and c["answer"] == "错误")
        results.append({"ok": ok, "why": c.get("why", ""), "answer": c["answer"]})

    passed = sum(1 for r in results if r["ok"])
    if passed < len(results):
        return {
            "stage": "learn",
            "message": f"还有 {len(results) - passed} 道自测没过，回去看一眼对应的那条，再答一次。",
            "artifacts": {"lesson_result": {"passed": passed, "total": len(results), "results": results}},
        }

    store.set_stage(session, "explain")
    return {
        "stage": "explain",
        "message": "自测通过了。现在换你当老师，把刚才学到的讲给我听。",
        "artifacts": {"lesson_result": {"passed": passed, "total": len(results), "results": results}},
    }


def handle_explain(session: Dict[str, Any], text: str) -> Dict[str, Any]:
    topic = kb.TOPIC_MAP[session["topic_id"]]
    text = (text or "").strip()
    if len(text) < 4:
        raise TeachError("再多写几个字吧，四个字我听不出你的思路")

    stalls = store.count_events(session, "stall")
    hesitation = sum(e["value"] for e in session["events"] if e["kind"] == "hesitation" and isinstance(e["value"], int))
    result = analysis.analyze(topic, text, session["persona"], stalls=stalls, hesitation_ms=hesitation)
    version = store.add_version(session, text, result)

    if len(session["versions"]) == 1:
        store.set_stage(session, "rebuttal")
        challenge = topic["rebuttal"]["challenge"]
        return {
            "stage": "rebuttal",
            "message": (
                f"{_praise_line(result)}\n\n"
                f"不过我想抬个杠：{challenge}\n\n"
                "你可以用教材原话、定义，或者一个反例来回应我。"
            ),
            "artifacts": {"analysis": result, "version": version["n"], "rebuttal_prompt": challenge},
        }

    prev = session["versions"][-2]["text"]
    diff = diffing.diff_versions(prev, text)
    store.set_stage(session, "transfer")
    return {
        "stage": "transfer",
        "message": (
            f"这一版明显更清楚了：{diff['summary']}。\n\n"
            "现在换三个方式检验一下：用自己的话说一遍、判断一句话的对错、再做一道题。"
            "三关都过，我才相信你是真会了，而不是背顺了。"
        ),
        "artifacts": {"analysis": result, "version": version["n"], "diff": diff,
                      "transfer": topic["transfer"]},
    }


# ---------------------------------------------------------------- 异议回应


def handle_rebuttal(session: Dict[str, Any], text: str) -> Dict[str, Any]:
    topic = kb.TOPIC_MAP[session["topic_id"]]
    if not (text or "").strip():
        raise TeachError("说点什么吧，哪怕只有一句「我觉得你是错的」")

    judge = analysis.judge_rebuttal(topic, text)
    session["rebuttal"] = judge
    store.set_stage(session, "revise")

    return {
        "stage": "revise",
        "message": (
            f"{judge['summary']}\n\n"
            f"现在重新讲一版，把刚才被质疑的那一步讲得更死一点（带上依据）。"
        ),
        "artifacts": {"rebuttal": judge},
    }


# ---------------------------------------------------------------- 跨表达


def handle_transfer(session: Dict[str, Any], answers: Dict[str, Any]) -> Dict[str, Any]:
    topic = kb.TOPIC_MAP[session["topic_id"]]
    last_scores = (session["versions"][-1]["analysis"] or {}).get("scores") if session["versions"] else None

    result = analysis.judge_transfer(topic, answers or {}, last_scores)
    session["transfer"] = result

    gaps = []
    for v in session["versions"]:
        gaps.extend((v["analysis"] or {}).get("gaps", []))
    tag = (gaps[0]["type"] if gaps else "CONCEPT_CONFUSION")

    linked = kb.linked_topics(session["topic_id"], tag)
    questions = kb.questions_for(session["topic_id"])
    cascade = {"trigger": tag, "topics": linked, "questions": questions}

    if not linked and not questions:
        store.set_stage(session, "done")
        return {"stage": "done", "message": result["summary"], "artifacts": {"transfer": result}}

    session["cascade"] = cascade
    store.set_stage(session, "cascade")

    return {
        "stage": "cascade",
        "message": f"{result['summary']}\n\n既然是「{kb._tag_label(tag)}」这一类的问题，我们把根挖出来。",
        "artifacts": {"transfer": result, "cascade": cascade},
    }


def handle_cascade_done(session: Dict[str, Any]) -> Dict[str, Any]:
    store.set_stage(session, "done")
    profile = store.student_profile(session["student_id"])
    return {
        "stage": "done",
        "message": _t(
            session,
            "这一轮走完了。你的能力雷达和错误链已经记下来了，老师那边能看到。",
            "这一轮结束啦，你已经比刚才讲得清楚了。",
        ),
        "artifacts": {"report": profile},
    }


# ---------------------------------------------------------------- 路由


def turn(session: Dict[str, Any], action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    stage = session["stage"]

    if action == "learn_check":
        if stage != "learn":
            raise TeachError("现在不是学习环节")
        return handle_lesson_check(session, payload.get("answers") or [])

    if action == "explain":
        if stage == "learn":
            raise TeachError("先把知识卡学完、自测通过，再来讲")
        if stage not in ("explain", "revise"):
            raise TeachError(f"当前阶段是 {stage}，不能再提交讲解")
        return handle_explain(session, payload.get("text", ""))

    if action == "rebuttal":
        if stage != "rebuttal":
            raise TeachError("现在不是异议环节")
        return handle_rebuttal(session, payload.get("text", ""))

    if action == "transfer":
        if stage != "transfer":
            raise TeachError("还没有到跨表达检验环节")
        return handle_transfer(session, payload.get("answers") or {})

    if action == "cascade_done":
        if stage != "cascade":
            raise TeachError("现在不需要确认漏洞连锁")
        return handle_cascade_done(session)

    if action == "stall":
        store.add_event(session, "stall")
        return {"stage": stage, "message": "记下了：你在这里卡了一下。", "artifacts": {}}

    if action == "hesitation":
        store.add_event(session, "hesitation", int(payload.get("ms") or 0))
        return {"stage": stage, "message": "", "artifacts": {}}

    raise TeachError(f"未知动作：{action}")
