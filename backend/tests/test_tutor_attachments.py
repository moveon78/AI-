import unittest


class TutorAttachmentContractTests(unittest.TestCase):
    def test_tutor_attachment_models_and_routes_are_available(self):
        from database import TutorAttachment
        from main import get_tutor_attachments, upload_tutor_attachment

        self.assertEqual(TutorAttachment.__tablename__, "tutor_attachments")
        self.assertTrue(callable(upload_tutor_attachment))
        self.assertTrue(callable(get_tutor_attachments))


if __name__ == "__main__":
    unittest.main()
