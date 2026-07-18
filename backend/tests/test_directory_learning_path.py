import json
import unittest
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

import database
from database import Base, LearningPath, PracticeRecord, Question, QuestionBank, User
from learning_path_service import (
    build_directory_outline,
    build_direct_directory_scope,
    get_owned_directory,
    merge_unfinished_stages,
    normalize_stage,
)
import main
from agents.path_agent import PathAgent


class DirectoryLearningPathTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.temp_directory.name) / 'task1.db'}")
        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.Session()
        token = uuid.uuid4().hex[:10]
        self.user = User(username=f"path_owner_{token}", email=f"path_owner_{token}@example.test", hashed_password="test")
        self.other_user = User(username=f"path_other_{token}", email=f"path_other_{token}@example.test", hashed_password="test")
        self.db.add_all([self.user, self.other_user])
        self.db.commit()
        self.db.refresh(self.user)
        self.db.refresh(self.other_user)

        self.parent = QuestionBank(
            user_id=self.user.id, name="数据结构", subject="数据结构", node_type="directory"
        )
        self.db.add(self.parent)
        self.db.commit()
        self.db.refresh(self.parent)

        self.child = QuestionBank(
            user_id=self.user.id, name="树与二叉树", subject="数据结构",
            parent_id=self.parent.id, node_type="directory"
        )
        self.grandchild = QuestionBank(
            user_id=self.user.id, name="二叉树遍历", subject="数据结构",
            parent_id=None, node_type="bank"
        )
        self.other_bank = QuestionBank(
            user_id=self.other_user.id, name="其他人的题库", subject="数据结构", node_type="bank"
        )
        self.db.add_all([self.child, self.grandchild, self.other_bank])
        self.db.commit()
        self.db.refresh(self.child)
        self.grandchild.parent_id = self.child.id
        self.db.commit()
        self.db.refresh(self.grandchild)
        self.db.refresh(self.other_bank)

        self.parent_question = self._question("父目录题", self.parent.id)
        self.child_question = self._question("子目录题", self.child.id)
        self.grandchild_question = self._question("孙目录题", self.grandchild.id)
        self.other_question = self._question("其他用户题", self.other_bank.id)
        self.db.add_all([self.parent_question, self.child_question, self.grandchild_question, self.other_question])
        self.db.commit()
        self.db.refresh(self.parent_question)
        self.db.refresh(self.child_question)
        self.db.refresh(self.other_question)

        self.db.add_all([
            PracticeRecord(user_id=self.user.id, question_id=self.parent_question.id, user_answer="A", is_correct=True, time_spent=20),
            PracticeRecord(user_id=self.other_user.id, question_id=self.child_question.id, user_answer="B", is_correct=False, time_spent=20),
            PracticeRecord(user_id=self.other_user.id, question_id=self.other_question.id, user_answer="A", is_correct=True, time_spent=20),
        ])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        self.temp_directory.cleanup()

    @staticmethod
    def _question(title, question_bank_id):
        return Question(
            title=title, content=title, question_type="single_choice", difficulty="easy",
            subject="数据结构", category="测试", question_bank_id=question_bank_id,
            options='["A", "B"]', correct_answer="A", explanation="测试解析",
        )

    def test_learning_path_binds_to_question_bank(self):
        self.assertIn("question_bank_id", inspect(LearningPath).columns)
        columns = {column["name"] for column in inspect(self.db.bind).get_columns("learning_paths")}
        self.assertIn("question_bank_id", columns)

    def test_lightweight_migration_adds_question_bank_id_to_isolated_legacy_sqlite_table(self):
        legacy_engine = create_engine(f"sqlite:///{Path(self.temp_directory.name) / 'legacy.db'}")
        try:
            with legacy_engine.begin() as connection:
                connection.execute(text("CREATE TABLE learning_paths (id INTEGER PRIMARY KEY, user_id INTEGER)"))

            original_engine = database.engine
            database.engine = legacy_engine
            try:
                database._run_lightweight_migrations()
                columns = {column["name"] for column in inspect(legacy_engine).get_columns("learning_paths")}
                indexes = {index["name"] for index in inspect(legacy_engine).get_indexes("learning_paths")}
            finally:
                database.engine = original_engine

            self.assertIn("question_bank_id", columns)
            self.assertIn("ix_learning_paths_question_bank_id", indexes)
        finally:
            legacy_engine.dispose()

    def test_parent_outline_recursively_sums_owned_descendant_question_progress(self):
        outline = build_directory_outline(self.db, self.user.id, self.parent.id)

        self.assertTrue(outline["is_parent_outline"])
        self.assertEqual(outline["summary"]["question_count"], 3)
        self.assertEqual(outline["summary"]["practiced_count"], 1)
        self.assertEqual(outline["summary"]["accuracy"], 100.0)
        self.assertEqual(outline["children"][0]["id"], self.child.id)
        self.assertEqual(outline["children"][0]["summary"]["question_count"], 2)

    def test_child_scope_uses_direct_questions_and_current_user_records_only(self):
        scope = build_direct_directory_scope(self.db, self.user.id, self.child.id)

        self.assertFalse(scope["is_parent_outline"])
        self.assertEqual(scope["summary"]["question_count"], 1)
        self.assertEqual(scope["summary"]["practiced_count"], 0)
        self.assertEqual(scope["summary"]["accuracy"], 0.0)
        self.assertEqual(scope["question_ids"], [self.child_question.id])

    def test_directory_access_rejects_other_users_directory(self):
        with self.assertRaises(HTTPException) as raised:
            get_owned_directory(self.db, self.user.id, self.other_bank.id)

        self.assertEqual(raised.exception.status_code, 404)

    def test_stage_normalization_includes_task_and_completion_defaults(self):
        stage = normalize_stage({"name": "树遍历", "tasks": [{"title": "后序遍历"}]}, 2)

        self.assertTrue(stage["id"])
        self.assertEqual(stage["status"], "pending")
        self.assertEqual(stage["recommended_question_count"], 0)
        self.assertEqual(stage["completion_criteria"], {"min_questions": 0, "min_accuracy": 0.7})
        self.assertTrue(stage["tasks"][0]["id"])
        self.assertFalse(stage["tasks"][0]["completed"])

    def test_stage_normalization_parses_completed_string_values(self):
        stage = normalize_stage({
            "tasks": [
                {"title": "文本 false", "completed": "false"},
                {"title": "文本 true", "completed": "true"},
                {"title": "数字 false", "completed": "0"},
                {"title": "数字 true", "completed": "1"},
            ]
        }, 1)

        self.assertEqual([task["completed"] for task in stage["tasks"]], [False, True, False, True])

    def test_merge_reevaluation_keeps_completed_stage_exactly(self):
        completed = {
            "id": "done", "status": "completed", "name": "已完成", "tasks": [{"id": "done_task", "completed": True}],
            "recommended_question_count": 3, "completion_criteria": {"min_questions": 3, "min_accuracy": 0.8},
        }
        stages = merge_unfinished_stages(
            [completed, {"id": "old", "status": "active", "name": "旧阶段", "tasks": []}],
            [{"name": "新的未完成阶段", "tasks": []}, {"name": "第二阶段", "tasks": []}],
        )

        self.assertEqual(stages[0], completed)
        self.assertEqual(stages[1]["status"], "active")
        self.assertEqual(stages[2]["status"], "pending")

    def test_merge_reevaluation_keeps_completed_stage_in_its_original_middle_position(self):
        completed = {"id": "done_middle", "status": "completed", "name": "中间已完成", "tasks": []}
        stages = merge_unfinished_stages(
            [
                {"id": "old_first", "status": "active", "name": "旧第一阶段", "tasks": []},
                completed,
                {"id": "old_last", "status": "pending", "name": "旧末阶段", "tasks": []},
            ],
            [{"name": "新第一阶段", "tasks": []}, {"name": "新末阶段", "tasks": []}],
        )

        self.assertEqual(stages[1], completed)
        self.assertEqual(stages[0]["name"], "新第一阶段")
        self.assertEqual(stages[2]["name"], "新末阶段")

    def test_merge_reevaluation_keeps_completed_tasks_from_unfinished_stage(self):
        stages = merge_unfinished_stages(
            [{
                "id": "active_stage", "status": "active", "name": "旧阶段",
                "tasks": [
                    {"id": "complete_by_id", "title": "旧标题", "topic": "遍历", "completed": "true", "note": "按 id 保留"},
                    {"id": "complete_by_title", "title": "稳定标题", "topic": "递归", "completed": True, "note": "按标题与知识点保留"},
                ],
            }],
            [{
                "name": "新阶段",
                "tasks": [
                    {"id": "complete_by_id", "title": "AI 覆盖标题", "topic": "遍历", "completed": False},
                    {"id": "ai_new_id", "title": "稳定标题", "topic": "递归", "completed": False},
                ],
            }],
        )

        tasks = stages[0]["tasks"]
        kept_by_id = next(task for task in tasks if task["id"] == "complete_by_id")
        kept_by_title = next(task for task in tasks if task["id"] == "complete_by_title")
        self.assertTrue(kept_by_id["completed"])
        self.assertEqual(kept_by_id["note"], "按 id 保留")
        self.assertTrue(kept_by_title["completed"])
        self.assertEqual(kept_by_title["note"], "按标题与知识点保留")


class DirectoryLearningPathApiTests(DirectoryLearningPathTests, unittest.IsolatedAsyncioTestCase):
    async def test_path_agent_prompt_includes_directory_data_and_diagnosis(self):
        agent = PathAgent()
        response = {"title": "树与二叉树路线", "description": "测试", "stages": [{"name": "基础", "goals": ["理解遍历"]}], "total_estimated_hours": 1}
        with patch("agents.path_agent.ai_client.chat", new=AsyncMock(return_value=json.dumps(response, ensure_ascii=False))) as chat:
            await agent.plan(
                {"goal_orientation": "期末考试"},
                {"directory_learning_data": {"directory_name": "树与二叉树", "summary": {"question_count": 6}}, "learning_diagnosis": {"weak_points": ["后序遍历"]}},
                "数据结构",
            )

        prompt = chat.await_args.kwargs["user_message"]
        self.assertIn("目录学习数据", prompt)
        self.assertIn("AI 学情诊断", prompt)
        self.assertIn("不得虚构", chat.await_args.kwargs["system_prompt"])

    async def test_plan_binds_a_child_directory_and_keeps_completed_work_on_reevaluation(self):
        generated_paths = [
            {"title": "树与二叉树学习路径", "description": "首版", "stages": [{"name": "遍历基础", "tasks": [{"id": "keep", "title": "完成先序", "completed": False}]}], "total_estimated_hours": 1},
            {"title": "树与二叉树学习路径", "description": "重评估", "stages": [{"name": "调整阶段", "tasks": [{"id": "keep", "title": "完成先序", "completed": False}]}], "total_estimated_hours": 2},
        ]
        with patch.object(main.orchestrator, "plan_learning_path", new=AsyncMock(side_effect=generated_paths)):
            created = await main.plan_path({"user_id": self.user.id, "directory_id": self.grandchild.id, "profile": {"goal_orientation": "考试"}, "target_settings": {"exam_date": "2026-08-01", "daily_minutes": 40}}, self.db)
            path = self.db.query(LearningPath).filter(LearningPath.id == created["id"]).first()
            completed_stages = json.loads(json.dumps(path.stages))
            completed_stages[0]["tasks"][0]["completed"] = True
            completed_stages[0]["status"] = "completed"
            path.stages = completed_stages
            self.db.commit()
            reevaluated = await main.plan_path({"user_id": self.user.id, "directory_id": self.grandchild.id, "reevaluate": True}, self.db)

        self.assertEqual(created["question_bank_id"], self.grandchild.id)
        self.assertEqual(reevaluated["stages"][0]["status"], "completed")
        self.assertTrue(reevaluated["stages"][0]["tasks"][0]["completed"])

    async def test_parent_directory_returns_outline_without_calling_ai(self):
        with patch.object(main.orchestrator, "plan_learning_path", new=AsyncMock()) as planner:
            response = await main.plan_path({"user_id": self.user.id, "directory_id": self.parent.id, "profile": {}}, self.db)

        planner.assert_not_awaited()
        self.assertTrue(response["is_parent_outline"])
        self.assertEqual(response["summary"]["question_count"], 3)
        self.assertEqual(response["question_bank_id"], self.parent.id)

    async def test_directory_plan_query_and_task_crud_are_user_scoped(self):
        path = LearningPath(user_id=self.user.id, question_bank_id=self.child.id, subject="数据结构", title="树路线", description="测试", stages=[{"id": "stage_1", "name": "基础", "status": "active", "sort_order": 1, "tasks": []}])
        self.db.add(path)
        self.db.commit()
        self.db.refresh(path)

        queried = main.get_directory_path_plan(self.user.id, self.child.id, self.db)
        self.assertEqual(queried["id"], path.id)
        created = main.create_path_task(path.id, {"user_id": self.user.id, "stage_id": "stage_1", "title": "完成两道遍历题", "target_count": 2}, self.db)
        self.assertEqual(created["title"], "完成两道遍历题")
        updated = main.update_path_task(path.id, created["id"], {"user_id": self.user.id, "completed": True}, self.db)
        self.assertTrue(updated["completed"])
        deleted = main.delete_path_task(path.id, created["id"], self.user.id, self.db)
        self.assertTrue(deleted["deleted"])
        with self.assertRaises(HTTPException) as raised:
            main.get_directory_path_plan(self.other_user.id, self.child.id, self.db)
        self.assertEqual(raised.exception.status_code, 404)

    def test_completed_stage_cannot_be_reordered(self):
        path = LearningPath(user_id=self.user.id, question_bank_id=self.child.id, subject="数据结构", title="树路线", description="测试", stages=[{"id": "done", "name": "已完成", "status": "completed", "sort_order": 1, "tasks": []}, {"id": "next", "name": "下一阶段", "status": "active", "sort_order": 2, "tasks": []}])
        self.db.add(path)
        self.db.commit()
        self.db.refresh(path)

        with self.assertRaises(HTTPException) as raised:
            main.reorder_path_stages(path.id, {"user_id": self.user.id, "stage_ids": ["next", "done"]}, self.db)
        self.assertEqual(raised.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
