import asyncio
import json
import unittest
from unittest.mock import AsyncMock

from database import Question, SessionLocal, init_db


class QuestionGenerationTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()

    def tearDown(self):
        self.db.query(Question).filter(Question.source_topic == "generation-regression-test").delete()
        self.db.commit()
        self.db.close()

    def test_short_answer_generation_accepts_json_examples_in_prompt_and_saves_question(self):
        import main

        response = json.dumps([{
            "title": "生成测试简答题",
            "content": "说明二叉树的一个特点。",
            "question_type": "short_answer",
            "difficulty": "medium",
            "subject": "测试",
            "category": "测试专题",
            "correct_answer": "二叉树的每个节点最多有两个子节点。",
            "answer_config": {
                "reference_answer": "每个节点最多有两个子节点。",
                "rubric": [{"point": "两个子节点", "score": 2}],
                "total_score": 2,
            },
            "explanation": "二叉树的每个节点最多有两个子节点。",
        }], ensure_ascii=False)
        original_chat = main.ai_client.chat
        main.ai_client.chat = AsyncMock(return_value=response)
        try:
            result = asyncio.run(main.generate_ai_questions({
                "subject": "测试",
                "topic": "generation-regression-test",
                "difficulty": "medium",
                "question_type": "short_answer",
                "count": 1,
            }, self.db))
        finally:
            main.ai_client.chat = original_chat

        self.assertEqual(len(result["questions"]), 1)
        question = self.db.query(Question).filter(Question.id == result["questions"][0]["id"]).one()
        self.assertEqual(question.question_type, "short_answer")
        self.assertIn("rubric", question.answer_config)

    def test_batch_generation_uses_extended_provider_timeout_and_compact_output(self):
        import main

        response = json.dumps([{
            "title": "生成测试题",
            "content": "二叉树的每个节点最多有几个孩子节点？",
            "question_type": "single_choice",
            "difficulty": "medium",
            "subject": "测试",
            "category": "树",
            "options": ["A. 1 个", "B. 2 个", "C. 3 个", "D. 无限个"],
            "correct_answer": "B",
            "explanation": "二叉树的每个节点最多有两个孩子节点。",
        }], ensure_ascii=False)
        original_chat = main.ai_client.chat
        mocked_chat = AsyncMock(return_value=response)
        main.ai_client.chat = mocked_chat
        try:
            asyncio.run(main.generate_ai_questions({
                "subject": "测试",
                "topic": "generation-regression-test",
                "difficulty": "medium",
                "question_type": "single_choice",
                "count": 5,
            }, self.db))
        finally:
            main.ai_client.chat = original_chat

        self.assertEqual(mocked_chat.await_args.kwargs["timeout"], 180.0)
        prompt = mocked_chat.await_args.kwargs["user_message"]
        self.assertIn("每题解析不超过 120 字", prompt)

    def test_generation_keeps_requested_questions_when_provider_is_temporarily_unavailable(self):
        import main

        original_chat = main.ai_client.chat
        main.ai_client.chat = AsyncMock(side_effect=main.XFYunServiceError("讯飞 Spark 网络请求失败"))
        try:
            result = asyncio.run(main.generate_ai_questions({
                "subject": "测试",
                "topic": "generation-regression-test",
                "difficulty": "medium",
                "question_type": "multiple_choice",
                "count": 3,
            }, self.db))
        finally:
            main.ai_client.chat = original_chat

        self.assertEqual(len(result["questions"]), 3)
        self.assertIn("已生成 3 道", result["message"])
        saved = self.db.query(Question).filter(Question.source_topic == "generation-regression-test").all()
        self.assertGreaterEqual(len(saved), 3)

    def test_generation_keeps_every_saved_question_in_the_requested_type(self):
        import main

        response = json.dumps([
            {
                "title": "混入题型一",
                "content": "判断二叉树是否为空。",
                "question_type": "true_false",
                "correct_answer": "true",
                "explanation": "测试。",
            },
            {
                "title": "混入题型二",
                "content": "选择二叉树的性质。",
                "question_type": "multiple_choice",
                "options": ["A. 选项一", "B. 选项二", "C. 选项三", "D. 选项四"],
                "correct_answer": "AC",
                "explanation": "测试。",
            },
        ], ensure_ascii=False)
        original_chat = main.ai_client.chat
        main.ai_client.chat = AsyncMock(return_value=response)
        try:
            result = asyncio.run(main.generate_ai_questions({
                "subject": "测试",
                "topic": "generation-regression-test",
                "difficulty": "medium",
                "question_type": "single_choice",
                "count": 5,
            }, self.db))
        finally:
            main.ai_client.chat = original_chat

        created = self.db.query(Question).filter(Question.id.in_([item["id"] for item in result["questions"]])).all()
        self.assertEqual(len(created), 5)
        self.assertTrue(all(question.question_type == "single_choice" for question in created))


if __name__ == "__main__":
    unittest.main()
