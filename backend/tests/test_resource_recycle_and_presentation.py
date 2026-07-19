import importlib
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, GeneratedResource, User


main = importlib.import_module("main")


class ResourceRecycleAndPresentationTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=engine)
        self.db = sessionmaker(bind=engine)()
        self.user = User(username="resource-user", email="resource@example.com", hashed_password="x")
        self.db.add(self.user)
        self.db.flush()
        self.resource = GeneratedResource(
            user_id=self.user.id,
            resource_type="presentation_deck",
            title="函数课件",
            topic="函数",
            content="{}",
        )
        self.db.add(self.resource)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_delete_moves_resource_to_recycle_bin_then_restore_and_purge(self):
        deleted = main.delete_resource(self.resource.id, self.user.id, self.db)
        self.assertEqual(deleted["message"], "资源已移入回收站")
        self.assertEqual(main.get_user_resources(self.user.id, db=self.db)["resources"], [])

        trash = main.get_resource_trash(self.user.id, self.db)
        self.assertEqual([item["id"] for item in trash["resources"]], [self.resource.id])

        restored = main.restore_resource(self.resource.id, {"user_id": self.user.id}, self.db)
        self.assertEqual(restored["message"], "资源已恢复")
        self.assertEqual(main.get_user_resources(self.user.id, db=self.db)["resources"][0]["id"], self.resource.id)

        main.delete_resource(self.resource.id, self.user.id, self.db)
        main.purge_resource(self.resource.id, self.user.id, self.db)
        self.assertIsNone(self.db.get(GeneratedResource, self.resource.id))

    def test_presentation_payload_returns_safe_slide_structure(self):
        payload = main._presentation_payload(
            '{"slides":[{"title":"函数定义","bullets":["输入", "输出"]}]}',
            "函数课件",
            "函数",
            "dark",
        )
        self.assertEqual(payload["template"], "dark")
        self.assertGreaterEqual(len(payload["slides"]), 3)
        self.assertEqual(payload["slides"][0]["title"], "函数定义")
        self.assertTrue(all(isinstance(slide["bullets"], list) for slide in payload["slides"]))

    def test_presentation_exporter_writes_a_downloadable_pptx(self):
        payload = main._presentation_payload(
            {"slides": [{"title": "函数定义", "bullets": ["输入", "输出"]}]},
            "函数课件",
            "函数",
            "mint",
        )
        relative = main._export_resource_presentation(payload, self.user.id, self.resource.id)
        target = Path(main.__file__).with_name("uploads") / relative
        try:
            self.assertTrue(target.exists())
            self.assertGreater(target.stat().st_size, 1024)
        finally:
            target.unlink(missing_ok=True)
