"""四维评分与历史记录的离线验证：python test_scoring.py"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import memory
from scoring import assess, score_answer, validate_rubric

RUBRIC = {
    "question": "什么是指针？请举例解释。", "knowledge": "C语言指针",
    "standard_answer": "指针变量保存对象地址，通过解引用访问对象。",
    "accuracy_focus": "区分地址和值", "key_points": ["指针变量是变量", "保存对象地址", "解引用访问对象"],
    "example_requirement": "结合代码举例", "causal_requirement": "解释地址和解引用的关系",
}


class ScoringTests(unittest.TestCase):
    def test_four_dimensions_and_coverage(self):
        response = {
            "accuracy": {"score": 1, "evidence": "说了‘指针就是地址’，基本方向对但不严谨"},
            "coverage": [{"level": 2, "evidence": "提到变量"}, {"level": 1, "evidence": "提到地址但不完整"},
                         {"level": 0, "evidence": "没说明解引用"}],
            "specificity": {"score": 0, "evidence": "没有代码实例"},
            "causality": {"score": 1, "evidence": "没有解释地址如何关联对象"},
        }
        with patch("scoring.chat", return_value=(json.dumps(response, ensure_ascii=False), None)):
            result = score_answer(RUBRIC, "指针就是地址")
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["dimensions"]["completeness"]["score"], 1)
        self.assertEqual(len(result["dimensions"]["completeness"]["coverage"]), 3)

    def test_optional_requirements_do_not_deduct(self):
        rubric = {**RUBRIC, "example_requirement": "", "causal_requirement": ""}
        response = {"accuracy": {"score": 2, "evidence": "正确"},
                    "coverage": [{"level": 2, "evidence": "已说明"}] * 3}
        with patch("scoring.chat", return_value=(json.dumps(response, ensure_ascii=False), None)):
            result = score_answer(rubric, "完整回答")
        self.assertEqual(result["total"], 8)
        self.assertIn("未要求举例", result["dimensions"]["specificity"]["evidence"])

    def test_diagnosis_followup_has_priority(self):
        diagnosis = {"status": "错误", "reason": "混淆地址和值", "followup": "请区分地址和值"}
        scoring = {"total": 2, "dimensions": {"accuracy": {"score": 0, "evidence": "错误"}}}
        with patch("scoring.diagnose", return_value=diagnosis), patch("scoring.score_answer", return_value=scoring):
            result = assess(RUBRIC, "p存储a的值")
        self.assertEqual(result["feedback"]["followup"], diagnosis["followup"])

    def test_rubric_and_score_persist(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[3]) as tmp:
            with patch.object(memory, "DB_PATH", Path(tmp) / "test.db"):
                memory.init()
                rubric = memory.save_rubric("student", validate_rubric(RUBRIC))
                record = memory.save_score("student", rubric["id"], "第一次", {"scoring": {"total": 3}})
                self.assertEqual(memory.rubric("student", rubric["id"])["question"], RUBRIC["question"])
                self.assertIsNone(memory.rubric("other", rubric["id"]))
                self.assertEqual(memory.score_history("student", rubric["id"])[0]["id"], record["id"])
                second = memory.save_rubric("student", {**RUBRIC, "question": "指针如何访问对象？"})
                memory.save_score("student", second["id"], "第二次", {"scoring": {"total": 6}})
                self.assertEqual([row["scoring"]["total"] for row in memory.knowledge_history("student", "C语言指针")], [3, 6])


if __name__ == "__main__":
    unittest.main()
