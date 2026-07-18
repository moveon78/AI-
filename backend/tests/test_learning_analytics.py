import asyncio
import json
import unittest
import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

from database import LearningDiagnosis, Question, QuestionBank, PracticeRecord, ReviewHistory, ReviewTask, SessionLocal, User, init_db


class LearningAnalyticsTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:10]
        self.user = User(username=f"analytics_{token}", email=f"analytics_{token}@example.test", hashed_password="test")
        self.other_user = User(username=f"analytics_other_{token}", email=f"analytics_other_{token}@example.test", hashed_password="test")
        self.db.add_all([self.user, self.other_user])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.other_user)

        self.directory = QuestionBank(user_id=self.user.id, name="数据结构", subject="数据结构", node_type="directory")
        self.bank = QuestionBank(user_id=self.user.id, name="树与二叉树", subject="数据结构", parent_id=None, node_type="bank")
        self.db.add_all([self.directory, self.bank])
        self.db.commit()
        self.bank.parent_id = self.directory.id
        self.db.commit()

        self.tree_question = Question(
            title="后序遍历", content="请判断后序遍历顺序", question_type="single_choice", difficulty="medium",
            subject="数据结构", category="二叉树遍历", question_bank_id=self.bank.id,
            options='["A", "B"]', correct_answer="A", explanation="测试解析"
        )
        self.system_question = Question(
            title="栈基础", content="请判断栈的特点", question_type="true_false", difficulty="easy",
            subject="数据结构", category="栈", options='[]', correct_answer="true", explanation="测试解析"
        )
        self.other_question = Question(
            title="其他用户题", content="不应出现在当前用户统计中", question_type="single_choice", difficulty="easy",
            subject="其他用户科目", category="隔离", options='["A"]', correct_answer="A", explanation="测试解析"
        )
        self.db.add_all([self.tree_question, self.system_question, self.other_question])
        self.db.commit()

        now = datetime.utcnow()
        self.db.add_all([
            PracticeRecord(user_id=self.user.id, question_id=self.tree_question.id, user_answer="B", is_correct=False, time_spent=40, created_at=now - timedelta(days=1)),
            PracticeRecord(user_id=self.user.id, question_id=self.system_question.id, user_answer="true", is_correct=True, time_spent=18, created_at=now - timedelta(days=2)),
            PracticeRecord(user_id=self.other_user.id, question_id=self.other_question.id, user_answer="A", is_correct=True, time_spent=5, created_at=now - timedelta(days=1)),
            PracticeRecord(user_id=self.user.id, question_id=self.system_question.id, user_answer="true", is_correct=True, time_spent=10, created_at=now - timedelta(days=40)),
        ])
        self.db.commit()

    def tearDown(self):
        self.db.query(LearningDiagnosis).filter(LearningDiagnosis.user_id.in_([self.user.id, self.other_user.id])).delete()
        self.db.query(ReviewHistory).filter(ReviewHistory.user_id.in_([self.user.id, self.other_user.id])).delete()
        self.db.query(ReviewTask).filter(ReviewTask.user_id.in_([self.user.id, self.other_user.id])).delete()
        self.db.query(PracticeRecord).filter(PracticeRecord.user_id.in_([self.user.id, self.other_user.id])).delete()
        self.db.query(Question).filter(Question.id.in_([self.tree_question.id, self.system_question.id, self.other_question.id])).delete()
        self.db.query(QuestionBank).filter(QuestionBank.user_id == self.user.id).delete()
        self.db.query(User).filter(User.id.in_([self.user.id, self.other_user.id])).delete()
        self.db.commit()
        self.db.close()

    def test_groups_only_current_user_recent_records_by_custom_bank_path(self):
        from learning_analytics import build_learning_analytics

        result = build_learning_analytics(self.db, self.user.id, dimension="bank_path", range_key="7d")

        self.assertEqual(result["summary"]["total_practiced"], 2)
        self.assertTrue(result["data_limited"])
        tree_row = next(row for row in result["rows"] if row["name"] == "树与二叉树")
        self.assertEqual(tree_row["path"], "我的题库 / 数据结构 / 树与二叉树")
        self.assertEqual(tree_row["accuracy"], 0.0)
        self.assertEqual(tree_row["wrong_count"], 1)
        self.assertNotIn("其他用户科目", [row["name"] for row in result["rows"]])

    def test_subject_scope_uses_requested_time_range_and_real_attempts(self):
        from learning_analytics import build_learning_analytics

        result = build_learning_analytics(self.db, self.user.id, dimension="subject", range_key="7d")

        self.assertEqual(result["summary"]["total_practiced"], 2)
        self.assertEqual(result["summary"]["correct_count"], 1)
        self.assertEqual(result["summary"]["accuracy"], 50.0)
        self.assertEqual(result["rows"][0]["name"], "数据结构")
        self.assertEqual(result["rows"][0]["total_practiced"], 2)
        self.assertEqual(result["rows"][0]["average_duration_seconds"], 29)

    def test_gets_latest_saved_diagnosis_for_the_same_user_and_scope(self):
        import main

        saved = LearningDiagnosis(
            user_id=self.user.id, dimension="subject", range_key="7d",
            data_snapshot=json.dumps({"summary": {"total_practiced": 2}}),
            diagnosis=json.dumps({"overview": "已有诊断", "weak_points": [], "reasons": [], "recommendations": []}),
        )
        self.db.add(saved)
        self.db.commit()

        response = main.get_learning_diagnosis(self.user.id, "subject", "7d", self.db)

        self.assertTrue(response["cached"])
        self.assertEqual(response["diagnosis"]["overview"], "已有诊断")

    def test_regeneration_sends_aggregate_snapshot_to_existing_spark_client(self):
        import main

        response_body = json.dumps({
            "overview": "数据结构练习需要巩固。",
            "weak_points": [{"subject": "数据结构", "topic": "二叉树遍历"}],
            "reasons": ["近 7 天二叉树遍历错题较集中。"],
            "recommendations": [{"action": "practice", "subject": "数据结构", "topic": "二叉树遍历", "recommended_count": 5, "text": "完成二叉树遍历专项 5 题"}],
        }, ensure_ascii=False)
        original_chat = main.ai_client.chat
        mocked_chat = AsyncMock(return_value=response_body)
        main.ai_client.chat = mocked_chat
        try:
            response = asyncio.run(main.generate_learning_diagnosis(
                self.user.id, {"dimension": "subject", "range_key": "7d"}, self.db
            ))
        finally:
            main.ai_client.chat = original_chat

        prompt = mocked_chat.await_args.args[1]
        self.assertEqual(response["diagnosis"]["overview"], "数据结构练习需要巩固。")
        self.assertEqual(response["diagnosis"]["weak_points"][0]["topic"], "二叉树遍历")
        self.assertIn("数据快照", prompt)
        self.assertNotIn("学生原始答案", prompt)


if __name__ == "__main__":
    unittest.main()
