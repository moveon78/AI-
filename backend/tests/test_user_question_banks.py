import asyncio
import unittest

from database import Question, QuestionBank, SessionLocal, User, init_db


class UserQuestionBankTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        self.user = User(username="question-bank-owner", email="question-bank-owner@example.com", hashed_password="test")
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        self.db.query(Question).filter(Question.source_topic == "custom-bank-regression-topic").delete()
        self.db.query(QuestionBank).filter(QuestionBank.user_id == self.user.id).delete()
        self.db.query(User).filter(User.id == self.user.id).delete()
        self.db.commit()
        self.db.close()

    def test_user_can_create_an_empty_question_bank_with_selected_options(self):
        import main

        result = asyncio.run(main.create_question_bank({
            "user_id": self.user.id,
            "name": "二叉树专项",
            "subject": "数据结构",
            "topic": "custom-bank-regression-topic",
            "difficulty": "medium",
            "question_type": "multiple_choice",
            "generate_initial_questions": False,
        }, self.db))

        bank = self.db.query(QuestionBank).filter(QuestionBank.id == result["bank"]["id"]).one()
        self.assertEqual(bank.user_id, self.user.id)
        self.assertEqual(bank.subject, "数据结构")
        self.assertEqual(bank.question_type, "multiple_choice")
        self.assertEqual(result["generated_count"], 0)


if __name__ == "__main__":
    unittest.main()
