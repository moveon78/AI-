import unittest
import uuid
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from database import SessionLocal, TutorKnowledgeCard, User, init_db


class TutorKnowledgeCardTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        suffix = uuid.uuid4().hex[:10]
        self.user = User(
            username=f"tutor_card_{suffix}",
            email=f"tutor_card_{suffix}@example.test",
            hashed_password="test",
        )
        self.other_user = User(
            username=f"tutor_card_other_{suffix}",
            email=f"tutor_card_other_{suffix}@example.test",
            hashed_password="test",
        )
        self.db.add_all([self.user, self.other_user])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.other_user)

    def tearDown(self):
        self.db.query(TutorKnowledgeCard).filter(
            TutorKnowledgeCard.user_id.in_([self.user.id, self.other_user.id])
        ).delete(synchronize_session=False)
        self.db.query(User).filter(
            User.id.in_([self.user.id, self.other_user.id])
        ).delete(synchronize_session=False)
        self.db.commit()
        self.db.close()

    async def create_card(self, user_id=None, conversation_key="tutor-card-main"):
        from main import create_tutor_knowledge_card

        messages = [
            {"role": "assistant", "content": "你好，我们一起梳理递归。"},
            {"role": "user", "content": "递归为什么一定需要终止条件？"},
            {"role": "assistant", "content": "终止条件会让递归调用收敛，避免无限调用栈。"},
            {"role": "user", "content": "那参数如何逐步靠近终止条件？"},
            {"role": "assistant", "content": "每层调用都应把规模缩小，例如 n 变为 n - 1。"},
        ]
        with patch("main.ai_client.chat", new=AsyncMock(return_value=(
            '{"title":"递归终止条件","keywords":["递归","终止条件"],'
            '"summary":"递归必须通过终止条件和规模递减保证调用收敛。"}'
        ))) as chat:
            result = await create_tutor_knowledge_card({
                "user_id": user_id or self.user.id,
                "conversation_key": conversation_key,
                "subject": "Python",
                "messages": messages,
            }, self.db)
        return result, chat

    async def test_create_uses_every_completed_question_and_answer_in_the_current_conversation(self):
        result, chat = await self.create_card()

        self.assertEqual(result["card"]["conversation_key"], "tutor-card-main")
        self.assertEqual(result["card"]["title"], "递归终止条件")
        self.assertLessEqual(len(result["card"]["summary"]), 120)
        self.assertEqual(result["card"]["keywords"], ["递归", "终止条件"])
        self.assertEqual(len(result["card"]["source_messages"]), 5)
        prompt = chat.await_args.args[1]
        self.assertIn("递归为什么一定需要终止条件？", prompt)
        self.assertIn("参数如何逐步靠近终止条件？", prompt)
        self.assertIn("规模缩小", prompt)

    async def test_rejects_messages_without_a_complete_question_and_answer(self):
        from main import create_tutor_knowledge_card

        with self.assertRaises(HTTPException) as captured:
            await create_tutor_knowledge_card({
                "user_id": self.user.id,
                "conversation_key": "incomplete",
                "messages": [{"role": "assistant", "content": "只有回答，不足以生成卡片。"}],
            }, self.db)

        self.assertEqual(captured.exception.status_code, 400)

    def test_summary_material_preserves_each_turn_within_the_model_input_limit(self):
        from main import TUTOR_KNOWLEDGE_CARD_MATERIAL_LIMIT, _tutor_card_material

        messages = [
            {"role": "user" if index % 2 else "assistant", "content": f"第{index}个问题 " + "内容" * 400}
            for index in range(100)
        ]
        material = _tutor_card_material(messages)

        self.assertLessEqual(len(material), TUTOR_KNOWLEDGE_CARD_MATERIAL_LIMIT)
        self.assertIn("第0个问题", material)
        self.assertIn("第99个问题", material)

    async def test_list_and_delete_are_scoped_to_the_owner_and_conversation(self):
        own_result, _ = await self.create_card()
        await self.create_card(conversation_key="another-conversation")
        await self.create_card(user_id=self.other_user.id)

        from main import delete_tutor_knowledge_card, list_tutor_knowledge_cards

        listed = list_tutor_knowledge_cards(self.user.id, "tutor-card-main", self.db)
        self.assertEqual([card["id"] for card in listed["cards"]], [own_result["card"]["id"]])

        with self.assertRaises(HTTPException) as captured:
            delete_tutor_knowledge_card(own_result["card"]["id"], self.other_user.id, self.db)
        self.assertEqual(captured.exception.status_code, 404)

        deleted = delete_tutor_knowledge_card(own_result["card"]["id"], self.user.id, self.db)
        self.assertEqual(deleted["deleted_id"], own_result["card"]["id"])


if __name__ == "__main__":
    unittest.main()
