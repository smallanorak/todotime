"""存储、提醒调度与设置窗口回归测试（不启动图形界面）。"""
import ast
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from core import db, reminder as rem  # noqa: E402


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path = db.DB_PATH
        if db._conn is not None:
            db._conn.close()
            db._conn = None
        db.DB_PATH = os.path.join(self.tmp.name, "todotime.db")
        db.init()

    def tearDown(self):
        if db._conn is not None:
            db._conn.close()
            db._conn = None
        db.DB_PATH = self.old_path
        self.tmp.cleanup()

    def test_periodic_roll_clears_reminder_state(self):
        future = datetime.now() + timedelta(minutes=5)
        todo_id = db.add_todo("吃药", "", future, "daily", "08:00")
        db.mark_notified([todo_id], datetime.now())
        db.set_snooze(todo_id, datetime.now() + timedelta(minutes=30))
        rolled, nxt = db.complete_or_roll(todo_id)
        self.assertTrue(rolled)
        self.assertIsNotNone(nxt)
        todo = db.get_todo(todo_id)
        self.assertFalse(todo["finished"])
        self.assertIsNone(todo["snooze_until"])
        self.assertIsNone(todo["last_notified_at"])

    def test_update_preserves_finished_state(self):
        todo_id = db.add_todo("写周报", "备注", datetime.now() + timedelta(hours=1))
        db.set_finished(todo_id, True)
        db.update_todo(todo_id, "写周报（改）", "新备注",
                       datetime.now() + timedelta(hours=2))
        todo = db.get_todo(todo_id)
        self.assertTrue(todo["finished"])
        self.assertEqual(todo["title"], "写周报（改）")

    def test_snooze_and_notified_persist(self):
        todo_id = db.add_todo("开会", "", datetime.now() + timedelta(minutes=5))
        until = datetime.now() + timedelta(minutes=30)
        db.set_snooze(todo_id, until)
        db.mark_notified([todo_id], until - timedelta(minutes=1))
        todo = db.get_todo(todo_id)
        self.assertEqual(todo["snooze_until"].replace(microsecond=0), until.replace(microsecond=0))
        self.assertIsNotNone(todo["last_notified_at"])

    def test_backup_export_import_roundtrip_and_auto_backup(self):
        db.add_todo("任务A", "r", datetime(2027, 1, 2, 9, 30))
        db.add_todo("任务B", "", datetime(2027, 1, 3, 10, 0), "weekly", "10:00", 4, "crazy")
        backup = os.path.join(self.tmp.name, "backup.json")
        db.backup_json(backup)
        with open(backup, encoding="utf-8") as f:
            payload = json.load(f)
        self.assertEqual(payload["version"], 1)
        self.assertEqual(len(payload["todos"]), 2)
        self.assertEqual(payload["todos"][1]["mode"], "crazy")

        db.clear_all()
        self.assertEqual(db.list_todos(), [])
        db.add_todo("导入前数据", "", datetime(2027, 1, 4, 9, 0))
        count, old_backup = db.import_json(backup)
        self.assertEqual(count, 2)
        self.assertTrue(old_backup and os.path.exists(old_backup))
        with open(old_backup, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["todos"][0]["title"], "导入前数据")
        titles = [t["title"] for t in db.list_todos()]
        self.assertEqual(titles, ["任务A", "任务B"])
        repeating = db.list_todos()[1]
        self.assertEqual(repeating["repeat"], "weekly")
        self.assertEqual(repeating["weekday"], 4)

    def test_import_rejects_invalid_backup_without_changing_data(self):
        db.add_todo("保留我", "", datetime(2027, 1, 2, 9, 30))
        bad = os.path.join(self.tmp.name, "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "todos": [{"title": "", "due": "bad"}]}, f)
        with self.assertRaises(ValueError):
            db.import_json(bad)
        self.assertEqual([t["title"] for t in db.list_todos()], ["保留我"])

    def test_clear_all_creates_backup(self):
        db.add_todo("清空前", "", datetime(2027, 1, 2, 9, 30))
        path = db.clear_all()
        self.assertTrue(path and os.path.exists(path))
        self.assertEqual(db.list_todos(), [])


class ReminderScheduleTest(unittest.TestCase):
    def _todo(self, due, **extra):
        base = {"due": due, "finished": False, "snooze_until": None, "last_notified_at": None}
        base.update(extra)
        return base

    def test_should_remind_respects_snooze(self):
        now = datetime(2026, 12, 29, 18, 0)
        todo = self._todo(now + timedelta(minutes=10), snooze_until=now + timedelta(minutes=30))
        self.assertFalse(rem.should_remind(todo, now, advance_minutes=30))
        self.assertTrue(rem.should_remind(
            todo, now + timedelta(minutes=30), advance_minutes=30))

    def test_next_trigger_uses_advance_window(self):
        due = datetime(2026, 12, 29, 18, 0)
        now = datetime(2026, 12, 29, 17, 0)
        todo = self._todo(due)
        self.assertEqual(rem.next_trigger_time(todo, now, 30, 30),
                         datetime(2026, 12, 29, 17, 30))

    def test_next_trigger_uses_snooze_and_re_nag(self):
        due = datetime(2026, 12, 29, 18, 0)
        now = datetime(2026, 12, 29, 17, 40)
        last = datetime(2026, 12, 29, 17, 30)
        todo = self._todo(due, last_notified_at=last,
                          snooze_until=datetime(2026, 12, 29, 18, 20))
        self.assertEqual(rem.next_trigger_time(todo, now, 30, 30),
                         datetime(2026, 12, 29, 18, 20))
        no_snooze = self._todo(due, last_notified_at=last)
        self.assertEqual(rem.next_trigger_time(no_snooze, now, 30, 30),
                         datetime(2026, 12, 29, 18, 0))


class SettingsWindowSourceTest(unittest.TestCase):
    def test_bg_swatch_handler_exists(self):
        path = Path(__file__).resolve().parent.parent / "src" / "ui" / "settings_window.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "SettingsWindow")
        methods = {n.name for n in cls.body if isinstance(n, ast.FunctionDef)}
        for required in ("_set_bg", "_import", "_export", "_clear", "_save"):
            self.assertIn(required, methods)


if __name__ == "__main__":
    unittest.main()