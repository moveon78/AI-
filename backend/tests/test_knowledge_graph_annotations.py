import unittest
import uuid

from database import SessionLocal, User, init_db


class KnowledgeGraphAnnotationTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:8]
        self.user = User(username=f"graph_{token}", email=f"graph_{token}@test", hashed_password="x")
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        from database import KnowledgeGraphAnnotation
        self.db.query(KnowledgeGraphAnnotation).filter(KnowledgeGraphAnnotation.user_id == self.user.id).delete()
        self.db.delete(self.user)
        self.db.commit()
        self.db.close()

    def test_ai_graph_annotations_keep_source_confidence_and_review_status(self):
        from main import get_knowledge_graph_annotations, upsert_knowledge_graph_annotation

        saved = upsert_knowledge_graph_annotation(self.user.id, {
            "course_key": "subject-Python", "entry_key": "node:decorator", "entry_type": "node",
            "payload": {"label": "装饰器", "type": "topic"}, "source": "AI 从课程资料提炼",
            "confidence": 0.84, "review_status": "pending_review",
        }, self.db)
        entries = get_knowledge_graph_annotations(self.user.id, "subject-Python", self.db)["items"]

        self.assertEqual(saved["source"], "AI 从课程资料提炼")
        self.assertEqual(saved["review_status"], "pending_review")
        self.assertEqual(entries[0]["confidence"], 0.84)


if __name__ == "__main__":
    unittest.main()
