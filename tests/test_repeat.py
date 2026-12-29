"""周期规则核心逻辑单测（不依赖 PyQt，可在 CI 无界面环境运行）。

跑法：python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from core import repeat  # noqa: E402


class RepeatRuleTest(unittest.TestCase):
    def test_is_repeat(self):
        self.assertFalse(repeat.is_repeat(""))
        self.assertFalse(repeat.is_repeat(None))
        self.assertTrue(repeat.is_repeat(repeat.DAILY))

    def test_daily_rolls_to_next_day_when_time_passed(self):
        after = datetime(2026, 12, 29, 10, 0)  # 周二 10:00
        self.assertEqual(repeat.next_occurrence(repeat.DAILY, "09:00", 0, after),
                         datetime(2026, 12, 30, 9, 0))

    def test_daily_same_day_when_time_ahead(self):
        after = datetime(2026, 12, 29, 8, 0)
        self.assertEqual(repeat.next_occurrence(repeat.DAILY, "09:00", 0, after),
                         datetime(2026, 12, 29, 9, 0))

    def test_workday_skips_weekend(self):
        friday_night = datetime(2026, 12, 25, 20, 0)  # 周五 20:00
        nxt = repeat.next_occurrence(repeat.WORKDAY, "09:00", 0, friday_night)
        self.assertEqual(nxt, datetime(2026, 12, 28, 9, 0))  # 下周一
        self.assertLess(nxt.weekday(), 5)

    def test_weekly_hits_target_weekday(self):
        after = datetime(2026, 12, 29, 10, 0)  # 周二
        nxt = repeat.next_occurrence(repeat.WEEKLY, "18:00", 4, after)  # 周五
        self.assertEqual(nxt, datetime(2027, 1, 1, 18, 0))
        self.assertEqual(nxt.weekday(), 4)

    def test_bad_clock_falls_back_to_default(self):
        after = datetime(2026, 12, 29, 8, 0)
        self.assertEqual(repeat.next_occurrence(repeat.DAILY, "not-a-clock", 0, after),
                         datetime(2026, 12, 29, 9, 0))

    def test_labels(self):
        self.assertEqual(repeat.label(repeat.DAILY, "06:00"), "每天 06:00")
        self.assertEqual(repeat.label(repeat.WORKDAY, "06:00"), "工作日 06:00")
        self.assertEqual(repeat.label(repeat.WEEKLY, "18:00", 4), "每周五 18:00")
        self.assertEqual(repeat.label(repeat.NONE, "06:00"), "")

    def test_describe(self):
        self.assertEqual(repeat.describe({"repeat": ""}), "")
        self.assertEqual(repeat.describe({"repeat": repeat.DAILY}), "↻ 每天 09:00")


if __name__ == "__main__":
    unittest.main()
