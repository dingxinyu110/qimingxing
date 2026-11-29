"""Build a trusted assessment rubric from the university course catalog."""

import importlib.util
from pathlib import Path

from scoring import validate_rubric


def _load_topics():
    path = Path(__file__).resolve().parents[1] / "teach" / "kb.py"
    spec = importlib.util.spec_from_file_location("qimingxing_college_kb", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("课程知识库无法加载")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TOPIC_MAP


TOPIC_MAP = _load_topics()


def rubric_for_topic(topic_id: str) -> dict:
    topic = TOPIC_MAP.get(topic_id)
    if not topic or topic.get("audience") != "college":
        raise KeyError(topic_id)
    points = [item["text"] for item in topic["keypoints"]]
    lesson = topic.get("lesson") or {}
    explanations = [item.get("d", "") for item in lesson.get("points", [])]
    return validate_rubric({
        "question": f"请讲解「{topic['title']}」的关键概念、条件和原理，并举例说明。",
        "knowledge": topic["summary"],
        "standard_answer": "；".join([topic["summary"], *points, *explanations]),
        "accuracy_focus": topic["summary"],
        "key_points": points,
        "example_requirement": f"用与「{topic['title']}」相关的具体例子说明",
        "causal_requirement": f"解释「{topic['title']}」的关键条件、步骤或结论为什么成立",
    })
