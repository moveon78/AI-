import unittest
import uuid

from database import PracticeRecord, Question, SessionLocal, User, init_db


class PracticeRecordRestoreTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:10]
        self.user = User(username=f"restore_{token}", email=f"restore_{token}@example.test", hashed_password="test")
        self.question = Question(
            title="恢复作答状态测试题",
            content="测试题干",
            question_type="single_choice",
            difficulty="easy",
            subject="测试",
            correct_answer="A",
            explanation="测试解析",
            options='["A. 正确", "B. 错误"]',
        )
        self.db.add_all([self.user, self.question])
        self.db.flush()
        self.record = PracticeRecord(
            user_id=self.user.id,
            question_id=self.question.id,
            user_answer="B",
            is_correct=False,
            time_spent=18,
            ai_analysis="测试分析",
        )
        self.db.add(self.record)
        self.db.commit()

    def tearDown(self):
        self.db.delete(self.record)
        self.db.delete(self.question)
        self.db.delete(self.user)
        self.db.commit()
        self.db.close()

    def test_user_can_restore_own_submitted_answer_by_record_id(self):
        from main import get_practice_record

        payload = get_practice_record(self.record.id, self.user.id, self.db)

        self.assertEqual(payload["id"], self.record.id)
        self.assertEqual(payload["question_id"], self.question.id)
        self.assertEqual(payload["user_answer"], "B")
        self.assertFalse(payload["is_correct"])
        self.assertEqual(payload["time_spent"], 18)
        self.assertEqual(payload["ai_analysis"], "测试分析")


if __name__ == "__main__":
    unittest.main()
