import unittest
import uuid

from database import KnowledgeCard, KnowledgeCardMessage, KnowledgeTree, Question, SessionLocal, User, init_db


class KnowledgeTreeRootMessageTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:10]
        self.user = User(username=f"tree_{token}", email=f"tree_{token}@example.test", hashed_password="test")
        self.question = Question(
            title="知识树根节点测试", content="解释二叉树遍历。", question_type="short_answer",
            difficulty="medium", subject="测试", correct_answer="参考要点", explanation="题目解析"
        )
        self.db.add_all([self.user, self.question])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.question)

    def tearDown(self):
        tree_ids = [item.id for item in self.db.query(KnowledgeTree).filter(KnowledgeTree.user_id == self.user.id).all()]
        card_ids = [item.id for item in self.db.query(KnowledgeCard).filter(KnowledgeCard.user_id == self.user.id).all()]
        if card_ids:
            self.db.query(KnowledgeCardMessage).filter(KnowledgeCardMessage.card_id.in_(card_ids)).delete(synchronize_session=False)
        if tree_ids:
            self.db.query(KnowledgeCard).filter(KnowledgeCard.tree_id.in_(tree_ids)).delete(synchronize_session=False)
            self.db.query(KnowledgeTree).filter(KnowledgeTree.id.in_(tree_ids)).delete(synchronize_session=False)
        self.db.delete(self.question)
        self.db.delete(self.user)
        self.db.commit()
        self.db.close()

    def test_root_card_keeps_the_followup_conversation_that_created_the_first_branch(self):
        from main import create_knowledge_card

        result = create_knowledge_card({
            "user_id": self.user.id,
            "question_id": self.question.id,
            "source_content": "后序遍历为什么要先处理左右子树？",
            "root_content": "先理解遍历顺序。",
            "root_messages": [
                {"role": "assistant", "content": "先理解遍历顺序。"},
                {"role": "user", "content": "为什么后序遍历要先左右子树？"},
                {"role": "assistant", "content": "因为根节点最后访问。"},
            ],
        }, self.db)

        messages = self.db.query(KnowledgeCardMessage).filter(
            KnowledgeCardMessage.card_id == result["root_node_id"]
        ).order_by(KnowledgeCardMessage.sequence).all()

        self.assertEqual([item.role for item in messages], ["assistant", "user", "assistant"])
        self.assertEqual([item.content for item in messages], [
            "先理解遍历顺序。", "为什么后序遍历要先左右子树？", "因为根节点最后访问。"
        ])


if __name__ == "__main__":
    unittest.main()
