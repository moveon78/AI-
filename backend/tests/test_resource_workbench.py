import unittest
import uuid
import zipfile
from pathlib import Path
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
    QuestionBank,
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
        self.custom_bank = QuestionBank(
            user_id=self.user.id,
            name="我的链表专项",
            subject="数据结构",
            topic="链表",
            node_type="bank",
        )
        self.db.add(self.custom_bank)
        self.db.flush()
        self.custom_question = Question(
            title="链表节点插入",
            content="说明如何在单链表头部插入节点。",
            subject="数据结构",
            category="链表插入",
            question_bank_id=self.custom_bank.id,
            difficulty="medium",
            question_type="short_answer",
            options="[]",
        )
        self.db.add(self.custom_question)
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
        self.db.delete(self.custom_question)
        self.db.delete(self.custom_bank)
        self.db.delete(self.question)
        self.db.query(User).filter(User.id.in_(user_ids)).delete(synchronize_session=False)
        self.db.commit()
        self.db.close()

    def test_resource_context_combines_path_weak_points_wrong_questions_reviews_and_recent_tutor_chat(self):
        from main import _resource_recent_tutor_summary, get_resource_learning_context

        context = get_resource_learning_context(self.user.id, None, self.db)

        self.assertEqual(context["subject"], "Python")
        self.assertEqual(context["current_stage"]["name"], "递归入门")
        self.assertIn("递归", context["topic_options"])
        self.assertEqual(context["wrong_questions"][0]["title"], "递归终止条件判断")
        self.assertEqual(context["reviews"][0]["title"], "复盘递归终止条件")
        self.assertIn("终止条件", context["recent_tutor_summary"])
        self.assertTrue(context["available_sources"])

        summary = _resource_recent_tutor_summary(ChatConversation(
            messages=[
                {"role": "assistant", "content": "### **递归**：先写 `if n == 0`，再调用函数。"},
                {"role": "user", "content": "我还不理解 **终止条件** 为什么重要。"},
            ],
        ))
        self.assertNotIn("###", summary)
        self.assertNotIn("**", summary)
        self.assertNotIn("`", summary)
        self.assertLessEqual(len(summary), 220)

    def test_resource_context_can_switch_between_official_and_user_question_banks(self):
        from main import get_resource_learning_context

        official = get_resource_learning_context(
            self.user.id, "Python", self.db, question_bank_scope="official"
        )
        custom = get_resource_learning_context(
            self.user.id, None, self.db,
            question_bank_scope="custom", question_bank_id=self.custom_bank.id,
        )

        self.assertEqual(official["question_bank"]["scope"], "official")
        self.assertIn("递归", official["topic_options"])
        self.assertEqual(custom["question_bank"]["id"], self.custom_bank.id)
        self.assertEqual(custom["question_bank"]["scope"], "custom")
        self.assertIn("链表插入", custom["topic_options"])
        self.assertNotIn("递归", custom["topic_options"])
        self.assertIn("我的题库", custom["source_path"])
        self.assertTrue(any(item["scope"] == "official" for item in custom["question_bank_options"]))
        self.assertTrue(any(item["id"] == self.custom_bank.id for item in custom["question_bank_options"]))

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
                "question_bank_scope": "official",
                "difficulty": "medium",
                "expected_minutes": 20,
            }, self.db)

        self.assertEqual(result["estimated_minutes"], 20)
        self.assertEqual(result["generation_params"]["expected_minutes"], 20)
        self.assertEqual(result["generation_params"]["question_bank_scope"], "official")
        self.assertEqual(result["generation_params"]["question_bank_id"], "official")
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

    async def test_resource_generation_bounds_large_client_context_before_agent_call(self):
        from main import RESOURCE_GENERATION_CONTEXT_MAX_CHARS, generate_resource

        generator = AsyncMock(return_value={
            "type": "lecture_doc", "title": "递归讲义", "content": "递归讲义", "tags": ["递归"],
        })
        with patch("main.orchestrator.generate_resources", new=generator):
            await generate_resource({
                "user_id": self.user.id,
                "resource_type": "lecture_doc",
                "topic": "递归",
                "subject": "Python",
                "context": "无关上下文" * 3000,
            }, self.db)

        self.assertLessEqual(len(generator.await_args.args[3]), RESOURCE_GENERATION_CONTEXT_MAX_CHARS)
        self.assertIn("递归", generator.await_args.args[3])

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

        with patch("agents.resource_agent.ai_client.chat", new=AsyncMock(return_value=(
            '{"title":"递归学习课件","content":{"slides":[{"title":"递归是什么","bullets":["基线条件","递推关系"]}]},"tags":["递归"],"estimated_minutes":10}'
        ))):
            presentation = await agent.generate("presentation_deck", "递归", {}, difficulty="easy")
        self.assertEqual(presentation["presentation_mode"], "pptx")
        self.assertIn("slides", presentation["content"])

    def test_presentation_payload_keeps_cover_teaching_and_reference_slides(self):
        from main import normalize_presentation_payload

        payload = normalize_presentation_payload({
            "slides": [
                {"title": "递归定义", "bullets": ["函数调用自身", "需要终止条件"]},
                {"title": "课堂练习", "bullets": ["写出基线条件"]},
            ]
        }, "递归", ["Python 算法教材"])

        self.assertEqual(payload["slides"][0]["layout"], "cover")
        self.assertTrue(any(slide["layout"] == "references" for slide in payload["slides"]))
        self.assertIn("递归", payload["slides"][0]["title"])

    def test_presentation_payload_keeps_the_selected_template(self):
        from main import normalize_presentation_payload

        payload = normalize_presentation_payload({"slides": []}, "递归", template="dark")

        self.assertEqual(payload["template"], "dark")

    async def test_generated_presentation_persists_download_file_metadata(self):
        from main import generate_resource, get_resource_detail

        generated = {
            "type": "presentation_deck",
            "title": "递归学习课件",
            "content": {"slides": [{"title": "递归定义", "bullets": ["函数调用自身"]}]},
            "tags": ["递归"],
            "presentation_mode": "pptx",
            "estimated_minutes": 10,
        }
        with patch("main.orchestrator.generate_resources", new=AsyncMock(return_value=generated)), patch(
            "main.export_resource_presentation", return_value=f"resources/{self.user.id}/resource_991.pptx"
        ):
            result = await generate_resource({
                "user_id": self.user.id,
                "resource_type": "presentation_deck",
                "topic": "递归",
                "subject": "Python",
                "presentation_template": "warm",
            }, self.db)

        self.assertEqual(
            result["generation_params"].get("presentation_file"),
            f"resources/{self.user.id}/resource_991.pptx",
        )
        detail = get_resource_detail(result["id"], self.user.id, self.db)
        self.assertEqual(detail["generation_params"].get("presentation_file"), f"resources/{self.user.id}/resource_991.pptx")
        self.assertEqual(detail["generation_params"].get("presentation_template"), "warm")
        self.assertEqual(__import__("json").loads(detail["content"])["template"], "warm")

    def test_presentation_export_creates_an_openable_editable_pptx(self):
        from main import export_resource_presentation, normalize_presentation_payload

        payload = normalize_presentation_payload({
            "slides": [{"title": "递归定义", "bullets": ["函数调用自身", "每次调用靠近基线条件"]}]
        }, "递归", ["Python 算法教材"])
        relative_path = export_resource_presentation(payload, self.user.id, 990000 + self.user.id)
        exported_path = Path(__file__).resolve().parents[1] / "uploads" / relative_path
        try:
            self.assertTrue(exported_path.exists())
            with zipfile.ZipFile(exported_path) as archive:
                self.assertIn("ppt/presentation.xml", archive.namelist())
                self.assertTrue(any(name.startswith("ppt/slides/slide") for name in archive.namelist()))
        finally:
            exported_path.unlink(missing_ok=True)

    def test_presentation_download_recovers_metadata_for_an_existing_deck_file(self):
        from main import download_resource_presentation, export_resource_presentation, normalize_presentation_payload

        resource = GeneratedResource(
            user_id=self.user.id,
            resource_type="presentation_deck",
            title="递归学习课件",
            content='{"slides": []}',
            generation_params={"presentation_mode": "pptx"},
        )
        self.db.add(resource)
        self.db.commit()
        self.db.refresh(resource)
        relative_path = export_resource_presentation(
            normalize_presentation_payload({"slides": []}, "递归"), self.user.id, resource.id
        )
        exported_path = Path(__file__).resolve().parents[1] / "uploads" / relative_path
        try:
            response = download_resource_presentation(resource.id, self.user.id, self.db)
            self.assertEqual(response.status_code, 200)
            self.db.refresh(resource)
            self.assertEqual(resource.generation_params.get("presentation_file"), relative_path)
        finally:
            exported_path.unlink(missing_ok=True)

    async def test_animation_content_and_resource_deletion_are_recoverable(self):
        from agents.resource_agent import normalize_resource_content
        from main import delete_resource, get_user_resources, permanently_delete_resource, restore_resource

        resource = GeneratedResource(
            user_id=self.user.id, resource_type="animation_script", title="递归动画演示方案",
            content='{"steps":[{"title":"基线条件","content":"展示 n = 0\\n停止调用"}]}',
        )
        self.db.add(resource)
        self.db.commit()
        self.db.refresh(resource)

        normalized = normalize_resource_content("animation_script", resource.content)
        self.assertIn("## 步骤 1：基线条件", normalized)
        self.assertIn("停止调用", normalized)

        delete_resource(resource.id, self.user.id, self.db)
        self.assertEqual(get_user_resources(self.user.id, db=self.db)["resources"], [])
        self.assertEqual(len(get_user_resources(self.user.id, include_deleted=True, db=self.db)["resources"]), 1)
        restore_resource(resource.id, self.user.id, self.db)
        self.assertEqual(len(get_user_resources(self.user.id, db=self.db)["resources"]), 1)
        delete_resource(resource.id, self.user.id, self.db)
        permanently_delete_resource(resource.id, self.user.id, self.db)
        self.assertEqual(get_user_resources(self.user.id, include_deleted=True, db=self.db)["resources"], [])

    async def test_resource_agent_bounds_prompt_for_spark_request(self):
        from agents.resource_agent import MAX_RESOURCE_USER_MESSAGE_CHARS, ResourceAgent

        agent = ResourceAgent()
        with patch("agents.resource_agent.ai_client.chat", new=AsyncMock(return_value=(
            '{"title":"递归讲义","content":"递归要点","tags":["递归"]}'
        ))) as chat:
            await agent.generate(
                "lecture_doc", "递归", {"history": "画像" * 3000},
                context="课程资料与对话摘要" * 3000,
            )

        prompt = chat.await_args.kwargs["user_message"]
        self.assertLessEqual(len(prompt), MAX_RESOURCE_USER_MESSAGE_CHARS)
        self.assertIn("主题/知识点：递归", prompt)
        self.assertIn("内容控制", prompt)

    def test_resource_agent_recovers_multiline_json_mind_map_content(self):
        from agents.resource_agent import extract_json_object

        generated = '''{
          "type": "mind_map",
          "title": "递归知识图谱",
          "content": "mindmap
            root((递归))
              终止条件
              递推关系",
          "tags": ["递归"]
        }'''

        parsed = extract_json_object(generated)

        self.assertEqual(parsed["type"], "mind_map")
        self.assertEqual(parsed["content"].splitlines()[0], "mindmap")
        self.assertIn("终止条件", parsed["content"])


if __name__ == "__main__":
    unittest.main()
