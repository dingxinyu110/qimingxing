"""离线验证三分类、证据、追问策略和异常返回：python test_diagnosis.py"""

import json
import unittest
from unittest.mock import patch

from diagnosis import diagnose
from llm_client import LLMCallError


INPUT = ("int a=3; int *p=&a; p 存储什么？", "指针变量保存地址", "p 保存 a 的地址", "p 保存 a 的值")


class DiagnosisTests(unittest.TestCase):
    def test_status_and_followup(self):
        for status, cause, followup in (("正确", None, None), ("错误", "概念混淆", "请区分"),
                                         ("不完整", "步骤跳跃", "中间推导")):
            response = {"status": status, "reason": "依据标准答案", "primary": None,
                        "secondary": None, "focus": ""}
            if cause:
                response.update(primary={"type": cause, "evidence": "p 保存 a 的值"}, focus="p 和 *p")
            with self.subTest(status=status), patch("diagnosis.chat", return_value=(json.dumps(response, ensure_ascii=False), None)):
                result = diagnose(*INPUT)
                self.assertEqual(result["status"], status)
                self.assertEqual(result["primary"]["type"] if cause else None, cause)
                if followup:
                    self.assertIn(followup, result["followup"])
                else:
                    self.assertIsNone(result["followup"])

    def test_rejects_unexplained_cause(self):
        response = {"status": "错误", "reason": "错", "primary": {"type": "概念混淆", "evidence": ""},
                    "secondary": None, "focus": "指针"}
        with patch("diagnosis.chat", return_value=(json.dumps(response, ensure_ascii=False), None)):
            with self.assertRaises(LLMCallError):
                diagnose(*INPUT)

    def test_requires_question_context(self):
        with self.assertRaises(ValueError):
            diagnose("", *INPUT[1:])


if __name__ == "__main__":
    unittest.main()
