import unittest
import uuid
from datetime import datetime, timedelta

from database import Question, ReviewHistory, ReviewTask, SessionLocal, User, init_db
from schemas import ReviewSubmit, ReviewTaskCreate


class ReviewApiTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:10]
        self.user = User(username=f"review_{token}", email=f"review_{token}@example.test", hashed_password="test")
        self.question = Question(
            title="复盘测试题", content="1 + 1 = ?", question_type="single_choice",
            difficulty="easy", subject="测试", options='["A. 2", "B. 3"]',
            correct_answer="A", explanation="1 加 1 等于 2"
        )
        self.db.add_all([self.user, self.question])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.question)

    def tearDown(self):
        self.db.query(ReviewHistory).filter(ReviewHistory.user_id == self.user.id).delete()
        self.db.query(ReviewTask).filter(ReviewTask.user_id == self.user.id).delete()
        self.db.delete(self.question)
        self.db.delete(self.user)
        self.db.commit()
        self.db.close()

    def test_create_reuses_existing_active_question_task(self):
        from main import create_review_task

        payload = ReviewTaskCreate(user_id=self.user.id, source_type="question", source_id=str(self.question.id))
        first = create_review_task(payload, self.db)
        second = create_review_task(payload, self.db)

        self.assertEqual(first["task"]["id"], second["task"]["id"])
        self.assertEqual(self.db.query(ReviewTask).filter(ReviewTask.user_id == self.user.id).count(), 1)

    def test_new_task_is_due_after_the_first_ten_minute_interval(self):
        from main import create_review_task

        created_after = datetime.utcnow()
        result = create_review_task(
            ReviewTaskCreate(user_id=self.user.id, source_type="question", source_id=str(self.question.id)), self.db
        )
        next_review_at = datetime.fromisoformat(result["task"]["next_review_at"])

        self.assertGreaterEqual(next_review_at, created_after + timedelta(minutes=9, seconds=55))

    def test_wrong_review_answer_resets_task_and_records_history(self):
        from main import create_review_task, submit_review_task

        task = create_review_task(
            ReviewTaskCreate(user_id=self.user.id, source_type="question", source_id=str(self.question.id)), self.db
        )["task"]
        result = submit_review_task(
            task["id"], ReviewSubmit(user_id=self.user.id, user_answer="B", rating="easy", time_spent=12), self.db
        )

        self.assertFalse(result["history"]["is_correct"])
        self.assertEqual(result["task"]["review_stage"], 0)
        self.assertEqual(result["task"]["current_interval"], 10)
        self.assertEqual(result["task"]["lapse_count"], 1)


if __name__ == "__main__":
    unittest.main()
