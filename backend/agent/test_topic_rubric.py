import unittest
from unittest.mock import patch

from topic_rubric import TOPIC_MAP, rubric_for_topic


class TopicRubricTests(unittest.TestCase):
    def test_every_college_topic_has_a_valid_rubric(self):
        for topic_id, topic in TOPIC_MAP.items():
            if topic.get("audience") == "college":
                with self.subTest(topic_id=topic_id):
                    rubric = rubric_for_topic(topic_id)
                    self.assertEqual(len(rubric["key_points"]), len(topic["keypoints"]))
                    self.assertTrue(rubric["standard_answer"])

    def test_unknown_topic_is_rejected(self):
        with self.assertRaises(KeyError):
            rubric_for_topic("not-a-course")

    def test_endpoint_uses_server_rubric_without_calling_a_model_in_test(self):
        from app import TopicAssessmentIn, assess_topic

        result = {"diagnosis": {"status": "正确"}, "scoring": {"total": 8}, "feedback": {}}
        with patch("app.quota.allow", return_value=True), patch("app.assess", return_value=result) as assess:
            response = assess_topic(TopicAssessmentIn(user_id="student-1", topic_id="math-limit", student_answer="两个极限都存在时才能拆开"))
        self.assertEqual(response, result)
        self.assertEqual(assess.call_args.args[0], rubric_for_topic("math-limit"))


if __name__ == "__main__":
    unittest.main()
