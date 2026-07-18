import unittest
import uuid
from unittest.mock import AsyncMock, patch

from database import (
    AgentWorkflowLog,
    ChatConversation,
    CourseMaterial,
    GeneratedResource,
    KnowledgeChunk,
    LearningPath,
    PracticeRecord,
    Question,
    ReviewTask,
    SessionLocal,
    User,
    init_db,
)


class ResourceWorkbenchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        suffix = uuid.uuid4().hex[:10]
        self.user = User(
            username=f"resource_workbench_{suffix}",
            email=f"resource_workbench_{suffix}@example.test",
            hashed_password="test",
        )
        self.other_user = User(
            username=f"resource_workbench_other_{suffix}",
            email=f"resource_workbench_other_{suffix}@example.test",
            hashed_password="test",
        )
        self.db.add_all([self.user, self.other_user])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.other_user)

        self.question = Question(
            title="递归终止条件判断",
            content="判断递归函数的终止条件是否正确。",
            subject="Python",
            category="递归",
            difficulty="medium",
            question_type="short_answer",
            options="[]",
        )
        self.db.add(self.question)
        self.db.flush()
        self.db.add(PracticeRecord(
            user_id=self.user.id,
            question_id=self.question.id,
            user_answer="没有终止条件",
            is_correct=False,
            time_spent=90,
        ))
        self.db.add(ReviewTask(
            user_id=self.user.id,
            question_id=self.question.id,
            source_type="question",
            source_id=f"question:{self.question.id}",
            title="复盘递归终止条件",
            subject="Python",
            source_content="递归终止条件",
            next_review_at=self.question.created_at,
        ))
        self.db.add(LearningPath(
            user_id=self.user.id,
            subject="Python",
            title="Python 算法路径",
            description="先建立递归基础。",
            stages=[{
                "name": "递归入门",
                "status": "active",
                "topics": ["递归", "终止条件"],
                "resources": ["递归讲义"],
            }],
        ))
        self.db.add(ChatConversation(
            user_id=self.user.id,
            scenario="tutor",
            conversation_key="resource-workbench-chat",
            subject="Python",
            title="递归辅导",
            messages=[
                {"role": "user", "content": "递归为什么要有终止条件？"},
                {"role": "assistant", "content": "终止条件保证调用能收敛，避免无限递归。"},
            ],
        ))
        material = CourseMaterial(
            user_id=self.user.id,
            title="Python 算法教材",
            subject="Python",
            content="递归由基线条件和递推关系组成。",
            chapters=[{"title": "递归"}],
            knowledge_points=["递归", "终止条件"],
            chunk_count=1,
        )
        self.db.add(material)
        self.db.flush()
        self.db.add(KnowledgeChunk(
            material_id=material.id,
            user_id=self.user.id,
            subject="Python",
            chapter_title="递归",
            chunk_index=0,
            content="递归函数必须定义基线条件，且每次调用都要靠近基线条件。",
            keywords=["递归", "终止条件"],
            source_title="Python 算法教材",
        ))
        self.db.commit()

    def tearDown(self):
        user_ids = [self.user.id, self.other_user.id]
        material_ids = [item.id for item in self.db.query(CourseMaterial).filter(CourseMaterial.user_id == self.user.id).all()]
        if material_ids:
            self.db.query(KnowledgeChunk).filter(KnowledgeChunk.material_id.in_(material_ids)).delete(synchronize_session=False)
        self.db.query(AgentWorkflowLog).filter(AgentWorkflowLog.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.query(GeneratedResource).filter(GeneratedResource.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.query(ChatConversation).filter(ChatConversation.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.query(LearningPath).filter(LearningPath.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.query(ReviewTask).filter(ReviewTask.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.query(PracticeRecord).filter(PracticeRecord.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.query(CourseMaterial).filter(CourseMaterial.user_id.in_(user_ids)).delete(synchronize_session=False)
        self.db.delete(self.question)
        self.db.query(User).filter(User.id.in_(user_ids)).delete(synchronize_session=False)
        self.db.commit()
        self.db.close()

    def test_resource_context_combines_path_weak_points_wrong_questions_reviews_and_recent_tutor_chat(self):
        from main import get_resource_learning_context

        context = get_resource_learning_context(self.user.id, None, self.db)

        self.assertEqual(context["subject"], "Python")
        self.assertEqual(context["current_stage"]["name"], "递归入门")
        self.assertIn("递归", context["topic_options"])
        self.assertEqual(context["wrong_questions"][0]["title"], "递归终止条件判断")
        self.assertEqual(context["reviews"][0]["title"], "复盘递归终止条件")
        self.assertIn("终止条件", context["recent_tutor_summary"])
        self.assertTrue(context["available_sources"])

    async def test_generated_resource_persists_context_parameters_reason_sources_and_resume_state(self):
        from main import create_review_task, generate_resource, get_resource_detail, update_resource_progress
        from schemas import ReviewTaskCreate

        generated = {
            "type": "code_example",
            "title": "递归终止条件最小示例",
            "content": "```python\ndef countdown(n):\n    if n == 0:\n        return\n    countdown(n - 1)\n```",
            "tags": ["递归", "终止条件"],
            "difficulty": "medium",
            "estimated_minutes": 5,
        }
        generator = AsyncMock(return_value=generated)
        with patch("main.orchestrator.generate_resources", new=generator):
            result = await generate_resource({
                "user_id": self.user.id,
                "resource_type": "code_example",
                "topic": "递归终止条件",
                "subject": "Python",
                "difficulty": "medium",
                "expected_minutes": 20,
            }, self.db)

        self.assertEqual(result["estimated_minutes"], 20)
        self.assertEqual(result["generation_params"]["expected_minutes"], 20)
        self.assertEqual(result["generation_params"]["question_id"], self.question.id)
        self.assertIn("资源预计学习时长：20 分钟", generator.await_args.args[3])
        self.assertIn("递归终止条件", result["related_knowledge_points"])
        self.assertTrue(result["generation_reason"])
        self.assertTrue(result["citations"])

        progress = update_resource_progress(result["id"], {
            "user_id": self.user.id,
            "progress_percent": 50,
            "is_favorited": True,
            "interaction_state": {"animation_step": 2, "mind_map_expanded": False},
        }, self.user.id, self.db)
        self.assertEqual(progress["progress_percent"], 50)
        self.assertTrue(progress["is_favorited"])

        detail = get_resource_detail(result["id"], self.user.id, self.db)
        self.assertEqual(detail["generation_params"]["expected_minutes"], 20)
        self.assertEqual(detail["interaction_state"]["animation_step"], 2)
        self.assertTrue(detail["is_favorited"])

        review = create_review_task(ReviewTaskCreate(
            user_id=self.user.id,
            source_type="resource",
            source_id=str(result["id"]),
        ), self.db)
        self.assertEqual(review["task"]["source_type"], "resource")
        self.assertIn("资源复盘", review["task"]["title"])

    async def test_resource_agent_uses_type_specific_code_and_animation_constraints(self):
        from agents.resource_agent import ResourceAgent

        agent = ResourceAgent()
        with patch("agents.resource_agent.ai_client.chat", new=AsyncMock(return_value=(
            '{"title":"递归示例","content":"print(1)","tags":["递归"],"estimated_minutes":10}'
        ))) as chat:
            await agent.generate("code_example", "递归", {}, difficulty="medium")
        code_prompt = chat.await_args.kwargs["user_message"]
        self.assertIn("最小可运行", code_prompt)
        self.assertIn("常见错误", code_prompt)

        with patch("agents.resource_agent.ai_client.chat", new=AsyncMock(return_value=(
            '{"title":"递归动画演示方案","content":"## 步骤 1\\n展示 n 的变化","tags":["递归"],"estimated_minutes":8}'
        ))):
            animation = await agent.generate("animation_script", "递归", {}, difficulty="easy")
        self.assertEqual(animation["presentation_mode"], "animation_plan")
        self.assertIn("动画演示方案", animation["title"])


if __name__ == "__main__":
    unittest.main()
