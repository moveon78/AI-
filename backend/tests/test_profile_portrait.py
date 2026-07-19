import unittest
import uuid

from database import SessionLocal, StudentProfile, User, init_db


class ProfilePortraitTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.db = SessionLocal()
        token = uuid.uuid4().hex[:8]
        self.user = User(username=f"portrait_{token}", email=f"portrait_{token}@test", hashed_password="x")
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)
        self.profile = StudentProfile(user_id=self.user.id, chat_history=[], weak_points=[], subject_interests=[])
        self.db.add(self.profile)
        self.db.commit()
        self.db.refresh(self.profile)

    def tearDown(self):
        self.db.query(StudentProfile).filter(StudentProfile.user_id == self.user.id).delete()
        self.db.delete(self.user)
        self.db.commit()
        self.db.close()

    def test_confirmed_dimension_is_not_overwritten_by_a_single_auto_update_and_keeps_history(self):
        from main import _apply_portrait_dimension_update, _profile_payload

        _apply_portrait_dimension_update(
            self.profile, "learning_pace", "适合稳步拆分任务", "用户在画像对话中确认", 0.92,
            source="manual", confirmed=True,
        )
        _apply_portrait_dimension_update(
            self.profile, "learning_pace", "近期练习间隔较短", "最近一次练习行为", 0.55,
            source="practice",
        )
        payload = _profile_payload(self.profile)

        dimension = payload["portrait_dimensions"]["learning_pace"]
        self.assertEqual(dimension["value"], "适合稳步拆分任务")
        self.assertTrue(dimension["confirmed"])
        self.assertTrue(any(item["source"] == "practice" for item in payload["portrait_history"]))

    def test_payload_contains_eight_chinese_facing_dimensions_and_privacy_settings(self):
        from main import _profile_payload

        payload = _profile_payload(self.profile)
        self.assertGreaterEqual(len(payload["portrait_dimensions"]), 8)
        self.assertIn("auto_update", payload["portrait_settings"])
        self.assertIn("personalized_recommendations", payload["portrait_settings"])


if __name__ == "__main__":
    unittest.main()
