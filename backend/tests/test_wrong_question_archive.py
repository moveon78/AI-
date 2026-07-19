import unittest
import uuid

from database import PracticeRecord, Question, ReviewTask, SessionLocal, User, init_db
from schemas import PracticeSubmit


class WrongQuestionArchiveTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:8]
        self.user = User(username=f"wrong_book_{token}", email=f"wrong_book_{token}@test", hashed_password="x")
        self.other = User(username=f"wrong_book_other_{token}", email=f"wrong_book_other_{token}@test", hashed_password="x")
        self.question = Question(
            title="二分查找边界", content="二分查找的时间复杂度是？", question_type="single_choice",
            difficulty="easy", subject="数据结构", category="二分查找", options='["A. O(log n)", "B. O(n)"]',
            correct_answer="A", explanation="每次查找范围减半。",
        )
        self.db.add_all([self.user, self.other, self.question])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.other)
        self.db.refresh(self.question)

    def tearDown(self):
        from database import WrongQuestion
        self.db.query(WrongQuestion).filter(WrongQuestion.user_id.in_([self.user.id, self.other.id])).delete()
        self.db.query(ReviewTask).filter(ReviewTask.user_id.in_([self.user.id, self.other.id])).delete()
        self.db.query(PracticeRecord).filter(PracticeRecord.user_id.in_([self.user.id, self.other.id])).delete()
        self.db.delete(self.question)
        self.db.delete(self.user)
        self.db.delete(self.other)
        self.db.commit()
        self.db.close()

    async def test_wrong_answers_upsert_an_isolated_archive_and_correct_answers_wait_for_consolidation(self):
        from main import get_wrong_questions, submit_practice

        wrong = PracticeSubmit(question_id=self.question.id, user_answer="B", answer_data={"selected": "B"})
        await submit_practice(wrong, self.user.id, self.db)
        await submit_practice(wrong, self.user.id, self.db)

        archived = get_wrong_questions(self.user.id, subject="数据结构", db=self.db)
        self.assertEqual(len(archived["items"]), 1)
        self.assertEqual(archived["items"][0]["error_count"], 2)
        self.assertEqual(archived["items"][0]["knowledge_point"], "二分查找")
        self.assertEqual(archived["items"][0]["mastery_status"], "needs_reinforcement")
        self.assertEqual(get_wrong_questions(self.other.id, db=self.db)["items"], [])

        correct = PracticeSubmit(question_id=self.question.id, user_answer="A", answer_data={"selected": "A"})
        await submit_practice(correct, self.user.id, self.db)
        item = get_wrong_questions(self.user.id, db=self.db)["items"][0]
        self.assertEqual(item["mastery_status"], "pending_consolidation")
        self.assertEqual(item["correct_streak"], 1)


if __name__ == "__main__":
    unittest.main()
