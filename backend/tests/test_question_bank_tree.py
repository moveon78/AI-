import asyncio
import unittest

from database import Question, QuestionBank, SessionLocal, User, init_db


class QuestionBankTreeTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        self.user = User(username="tree-bank-owner", email="tree-bank-owner@example.com", hashed_password="test")
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        self.db.query(Question).filter(Question.source_topic == "tree-bank-test").delete()
        self.db.query(QuestionBank).filter(QuestionBank.user_id == self.user.id).delete()
        self.db.query(User).filter(User.id == self.user.id).delete()
        self.db.commit()
        self.db.close()

    def test_directory_tree_can_be_deleted_and_restored_with_its_questions(self):
        import main

        directory = asyncio.run(main.create_question_bank({
            "user_id": self.user.id, "name": "数据结构", "subject": "数据结构",
            "node_type": "directory", "generate_initial_questions": False,
        }, self.db))["bank"]
        bank = asyncio.run(main.create_question_bank({
            "user_id": self.user.id, "name": "树与二叉树", "subject": "数据结构",
            "topic": "tree-bank-test", "parent_id": directory["id"],
            "generate_initial_questions": False,
        }, self.db))["bank"]
        question = Question(
            title="树测试题", content="树的根节点是什么？", question_type="single_choice",
            difficulty="easy", subject="数据结构", category="树", question_bank_id=bank["id"],
            source_topic="tree-bank-test", options='["A. 顶部节点", "B. 叶子节点"]',
            correct_answer="A", explanation="根节点位于树的最上层。",
        )
        self.db.add(question)
        self.db.commit()

        main.delete_question_bank_node(directory["id"], self.user.id, self.db)
        self.db.refresh(question)
        self.assertIsNotNone(question.deleted_at)

        trash = main.get_question_bank_trash(self.user.id, self.db)
        self.assertEqual(trash["items"][0]["id"], directory["id"])

        main.restore_question_bank_node(directory["id"], {"user_id": self.user.id}, self.db)
        self.db.refresh(question)
        self.assertIsNone(question.deleted_at)
        tree = main.get_question_bank_tree(self.user.id, self.db)
        self.assertEqual(tree["nodes"][0]["children"][0]["id"], bank["id"])


if __name__ == "__main__":
    unittest.main()
