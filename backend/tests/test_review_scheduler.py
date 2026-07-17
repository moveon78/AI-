import unittest
from datetime import datetime, timedelta

from review_scheduler import ReviewScheduler


class ReviewSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.scheduler = ReviewScheduler()
        self.now = datetime(2026, 7, 17, 9, 0, 0)

    def test_forget_resets_to_ten_minutes(self):
        result = self.scheduler.schedule(stage=3, rating="forgot", is_correct=True, now=self.now)

        self.assertEqual(result.stage, 0)
        self.assertEqual(result.interval_minutes, 10)
        self.assertEqual(result.next_review_at, self.now + timedelta(minutes=10))
        self.assertEqual(result.lapse_increment, 1)

    def test_wrong_answer_is_always_treated_as_forgot(self):
        result = self.scheduler.schedule(stage=4, rating="easy", is_correct=False, now=self.now)

        self.assertEqual(result.stage, 0)
        self.assertEqual(result.interval_minutes, 10)
        self.assertEqual(result.lapse_increment, 1)

    def test_mastered_advances_on_the_standard_interval(self):
        result = self.scheduler.schedule(stage=1, rating="mastered", is_correct=True, now=self.now)

        self.assertEqual(result.stage, 2)
        self.assertEqual(result.interval_minutes, 3 * 24 * 60)
        self.assertEqual(result.next_review_at, self.now + timedelta(days=3))


if __name__ == "__main__":
    unittest.main()
