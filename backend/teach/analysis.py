"""讲解分析引擎：拆逻辑链、判对错、找漏洞、生成反例。

默认走「规则引擎」，离线、可解释、0 延迟，比赛现场不怕断网；
配置了 API Key 且打开 TEACH_USE_LLM=1 时，会先请大模型做更细的语义判断，
失败就自动回退到规则——保证任何情况下都能出结果。
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional

import kb

EXAMPLE_WORDS = ("例如", "比如", "举个", "像是", "好比", "打比方")
CONNECTIVES = ("因为", "所以", "首先", "其次", "然后", "因此", "如果", "那么")
HEDGE_WORDS = ("反正", "大概", "应该吧", "差不多", "好像", "可能吧")


# ---------------------------------------------------------------- 基础


def _hit(text: str, words) -> bool:
    return any(w in text for w in words)


def _kp_covered(text: str, kp: Dict[str, Any]) -> bool:
    return _hit(text, kp["kw"])


def _trap_hits(topic: Dict[str, Any], text: str) -> List[Dict[str, Any]]:
    hits = []
    for trap in topic.get("traps", []):
        if re.search(trap["pattern"], text):
            hits.append(trap)
    return hits


def _sentences(text: str) -> List[str]:
    parts = re.split(r"[。！？!?；;\n]", text)
    return [p.strip() for p in parts if len(p.strip()) >= 2]


# ---------------------------------------------------------------- 主分析


def analyze(topic: Dict[str, Any], text: str, persona: str = "novice",
            stalls: int = 0, hesitation_ms: int = 0) -> Dict[str, Any]:
    text = (text or "").strip()
    kps = topic["keypoints"]

    covered = [kp for kp in kps if _kp_covered(text, kp)]
    missing = [kp for kp in kps if kp not in covered]
    traps = _trap_hits(topic, text)

    steps = _build_steps(topic, text, covered, traps, missing)
    coverage = len(covered) / max(len(kps), 1)

    scores = _scores(topic, text, coverage, traps, stalls, hesitation_ms)
    gaps = _gaps(missing, traps, text, coverage)

    verdict = "correct" if (coverage >= 0.9 and not traps) else ("wrong" if coverage < 0.4 else "partial")
    counterexample = _counterexample(topic, gaps, missing, traps)
    praise = _praise(covered, kps)

    return {
        "steps": steps,
        "scores": scores,
        "source": "local",
        "gaps": gaps,
        "coverage": round(coverage, 2),
        "verdict": verdict,
        "praise": praise,
        "counterexample": counterexample,
        "misconception": (gaps[0]["desc"] if gaps else ""),
        "persona": persona,
        "traps": [t["desc"] for t in traps],
    }


def _build_steps(topic, text, covered, traps, missing) -> List[Dict[str, Any]]:
    """把学生的话拆成一条逻辑链：每句一个节点，标记 ok / weak / wrong。"""
    steps: List[Dict[str, Any]] = []
    kps = topic["keypoints"]

    for idx, sent in enumerate(_sentences(text)[:8], start=1):
        matched = next((kp for kp in kps if _kp_covered(sent, kp)), None)
        trap = next((t for t in traps if re.search(t["pattern"], sent)), None)

        if trap:
            status, note = "wrong", trap["desc"]
        elif matched:
            status, note = "ok", f"对应知识点：{matched['text']}"
        else:
            status, note = "weak", "这句没有落到具体知识点上，像在绕圈"

        steps.append({
            "id": len(steps) + 1,
            "claim": sent[:120],
            "status": status,
            "kp_id": matched["id"] if matched else None,
            "note": note,
        })

    for kp in missing:
        steps.append({
            "id": len(steps) + 1,
            "claim": f"（没有讲到）{kp['text']}",
            "status": "missing",
            "kp_id": kp["id"],
            "note": "这一步是空着的，逻辑链在这里断了",
        })

    if not steps:
        steps.append({
            "id": 1, "claim": "（还没开始讲）", "status": "missing",
            "kp_id": None, "note": "先试着用两三句话把它讲清楚",
        })
    return steps


def _scores(topic, text, coverage, traps, stalls, hesitation_ms) -> Dict[str, float]:
    concept = 1 + 4 * coverage
    if traps:
        concept = max(1.0, concept - 1.2 * len(traps))

    logic = 1 + 4 * coverage
    if len(_sentences(text)) <= 1:
        logic = min(logic, 2.0)

    example = 4.5 if _hit(text, EXAMPLE_WORDS) else (2.0 if coverage > 0 else 1.0)
    clarity = 4.0 if 12 <= len(text) <= 240 else 2.5
    if _hit(text, HEDGE_WORDS):
        clarity -= 1.0
    if _hit(text, CONNECTIVES):
        clarity += 0.5

    stability = 5.0 - stalls * 0.8 - (1.0 if hesitation_ms > 20000 else 0.0)

    def clamp(v):
        return round(max(1.0, min(5.0, float(v))), 1)

    return {
        "concept": clamp(concept),
        "logic": clamp(logic),
        "example": clamp(example),
        "clarity": clamp(clarity),
        "stability": clamp(stability),
    }


def _gaps(missing, traps, text, coverage) -> List[Dict[str, Any]]:
    gaps: List[Dict[str, Any]] = []

    for t in traps:
        gaps.append({"type": "CONCEPT_CONFUSION", "kp_id": None, "desc": t["desc"]})

    for kp in missing:
        gaps.append({
            "type": "STEP_MISSING", "kp_id": kp["id"],
            "desc": f"没有讲到「{kp['text']}」，逻辑链在这里断了",
        })

    if len(text) < 20 and coverage < 0.6:
        gaps.append({"type": "VAGUE_EXPRESSION", "kp_id": None, "desc": "讲得太短，听的人抓不住要点"})

    if not _hit(text, EXAMPLE_WORDS) and coverage > 0:
        gaps.append({"type": "EXAMPLE_MISMATCH", "kp_id": None, "desc": "全程没有例子，抽象的说法容易飘"})

    return gaps[:4]


def _praise(covered, kps) -> str:
    if not covered:
        return "愿意开口讲，本身就已经比看视频强了。"
    kp = covered[0]
    return f"你把「{kp['text']}」这一点讲到了，方向是对的。"


def _counterexample(topic, gaps, missing, traps) -> Dict[str, Any]:
    """基于漏洞生成一个反例：让抽象的错误变成看得见的具体后果。"""
    if traps:
        t = traps[0]
        return {
            "scenario": f"照你说的做，会遇到这个坑：{t['desc']}",
            "question": "你能不能举一个「按你说的做就会算错」的具体例子？",
            "why": "能举出反例，说明你真的知道边界在哪。",
        }

    if missing:
        kp = missing[0]
        return {
            "scenario": f"假设题目刚好考到「{kp['text']}」这一环，而你刚才没提它。",
            "question": f"如果换成一道必须用到「{kp['text']}」的题，你会怎么补上这一步？",
            "why": "缺口不是背漏了，而是推理时跳过了。",
        }

    kp = topic["keypoints"][0]
    return {
        "scenario": f"你讲的「{kp['text']}」在简单情形下成立，但如果条件反过来呢？",
        "question": "把你的说法里的条件改一个，结论还成立吗？举个反例试试。",
        "why": "能自己找到边界，才算真掌握。",
    }


# ---------------------------------------------------------------- 异议环节


WAIVER_WORDS = ("你说得对", "是我错了", "可能我错", "那好吧", "确实不对", "我记错")
EVIDENCE_WORDS = ("教材", "课本", "定义", "定理", "原话", "页", "反例", "因为", "根据")


def judge_rebuttal(topic: Dict[str, Any], text: str) -> Dict[str, Any]:
    """AI 提出异议后，判断学生是坚持住、被带偏，还是借机修正。"""
    text = (text or "").strip()
    has_evidence = _hit(text, EVIDENCE_WORDS)
    wavered = _hit(text, WAIVER_WORDS) and not has_evidence

    if wavered:
        stance = "wavered"
        summary = "你被我的语气带偏了。其实你原来的说法是对的，理由也很清楚——下次先看证据，再看语气。"
    elif has_evidence:
        stance = "held"
        summary = "你没有被带偏，而且用教材/定义支撑了自己的判断。这种「有证据的坚持」才是对的。"
    else:
        stance = "unsure"
        summary = "你没有直接下结论，这比硬撑好。但最好明确说出依据：哪条定义、哪个反例。"

    return {
        "stance": stance,
        "summary": summary,
        "evidence": has_evidence,
        "correct_statement": topic["rebuttal"]["claim"],
        "hint": topic["rebuttal"]["hint"],
    }


# ---------------------------------------------------------------- 跨表达检验


def judge_transfer(topic: Dict[str, Any], answers: Dict[str, Any],
                   explain_scores: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """三个任务：复述 / 判断 / 做题，防止「会背不会用」。"""
    t = topic["transfer"]
    results = []

    retell = (answers.get("retell") or "").strip()
    kw = t["retell"]["kw"]
    hit = [w for w in kw if w in retell]
    retell_ok = len(hit) >= max(1, math.ceil(len(kw) * 0.4))
    results.append({
        "task": "retell", "label": "用自己的话说",
        "ok": retell_ok,
        "detail": f"覆盖了 {len(hit)}/{len(kw)} 个关键点",
    })

    judge_pick = answers.get("judge")
    judge_ok = (judge_pick is not None) and (bool(judge_pick) == bool(t["judge"]["answer"]))
    results.append({
        "task": "judge", "label": "判断对错",
        "ok": judge_ok,
        "detail": t["judge"]["why"] if not judge_ok else "判断正确",
    })

    solve_pick = (answers.get("solve") or "").strip().upper()
    solve_ok = solve_pick == t["solve"]["answer"]
    results.append({
        "task": "solve", "label": "做题",
        "ok": solve_ok,
        "detail": t["solve"]["why"] if not solve_ok else "选择正确",
    })

    passed = sum(1 for r in results if r["ok"])
    memorized = False
    if explain_scores and explain_scores.get("concept", 0) >= 4 and passed <= 1:
        memorized = True

    return {
        "results": results,
        "passed": passed,
        "total": len(results),
        "memorized": memorized,
        "summary": (
            "讲得挺顺，但换个方式就露馅了——这是背下来的，不是想明白的。"
            if memorized else
            f"三个任务过了 {passed} 个。讲和用是一致的，可以进入下一步。"
            if passed >= 2 else
            "讲的时候还可以，用的时候就卡住了，建议回到刚才的逻辑链再走一遍。"
        ),
    }
