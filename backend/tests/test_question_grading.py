import unittest

from question_grading import grade_question, normalize_question_type


class QuestionGradingTests(unittest.TestCase):
    def test_legacy_essay_normalizes_to_short_answer(self):
        self.assertEqual(normalize_question_type("essay"), "short_answer")

    def test_multiple_choice_requires_exact_set(self):
        question = {
            "question_type": "multiple_choice",
            "correct_answer": "AC",
            "answer_config": None,
            "type_config": None,
        }
        correct = grade_question(question, {"selected": ["C", "A"]})
        wrong = grade_question(question, {"selected": ["A", "B", "C"]})
        self.assertTrue(correct["is_correct"])
        self.assertFalse(wrong["is_correct"])

    def test_true_false_accepts_boolean_answer_data(self):
        question = {
            "question_type": "true_false",
            "correct_answer": "true",
            "answer_config": None,
            "type_config": None,
        }
        self.assertTrue(grade_question(question, {"value": True})["is_correct"])
        self.assertFalse(grade_question(question, {"value": False})["is_correct"])

    def test_fill_blank_normalizes_case_full_width_and_numeric_tolerance(self):
        question = {
            "question_type": "fill_blank",
            "correct_answer": "",
            "type_config": {"ignore_spaces": True},
            "answer_config": {
                "blanks": [
                    {"answers": ["CPU"]},
                    {"answers": ["3.14"], "numeric_tolerance": 0.02},
                ]
            },
        }
        result = grade_question(question, {"blanks": [" ｃｐｕ ", "3.15"]})
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["grading_detail"]["blank_results"], [True, True])

    def test_short_answer_is_scored_without_a_binary_correctness_verdict(self):
        question = {
            "question_type": "short_answer",
            "correct_answer": "",
            "type_config": None,
            "answer_config": {
                "reference_answer": "栈遵循后进先出，队列遵循先进先出。",
                "rubric": [
                    {"point": "后进先出", "score": 2},
                    {"point": "先进先出", "score": 3},
                ],
                "total_score": 5,
            },
        }
        result = grade_question(question, {"text": "栈的特点是后进先出。"})
        self.assertEqual(result["score"], 2)
        self.assertIsNone(result["is_correct"])
        self.assertTrue(result["grading_detail"]["subjective"])
        self.assertEqual(result["grading_detail"]["rubric_results"][0]["earned_score"], 2)
        self.assertEqual(result["grading_detail"]["rubric_results"][1]["earned_score"], 0)


if __name__ == "__main__":
    unittest.main()
