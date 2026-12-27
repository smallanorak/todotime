"""功能自检：不依赖人工点击，直接调用界面方法。"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from core import autostart, db  # noqa: E402
from core import reminder as rem  # noqa: E402
from ui.dialogs import EditorDialog, ScheduleDialog  # noqa: E402
from ui.main_window import App  # noqa: E402

LOG = open(os.path.join(os.environ["TEMP"], "smoke_result.txt"), "w", encoding="utf-8")


def log(*args):
    print(*args, file=LOG, flush=True)


def check(name, ok):
    log(("PASS " if ok else "FAIL ") + name)


app = App()


def run():
    db.clear_all()

    # 1 增
    app.quick_entry.delete(0, "end")
    app.quick_entry.insert(0, "自检待办A")
    app._quick_add()
    todos = db.list_todos()
    check("新增待办", len(todos) == 1 and todos[0]["title"] == "自检待办A")

    # 2 改
    todo = todos[0]
    db.update_todo(todo["id"], "自检待办A-改", "备注", datetime.now() + timedelta(hours=5))
    check("编辑待办", db.list_todos()[0]["title"] == "自检待办A-改")

    # 3 完成
    t = db.list_todos()[0]
    db.set_finished(t["id"], True)
    check("标记完成", db.list_todos()[0]["finished"] is True)
    app.set_filter("已完成")
    app.refresh()
    check("筛选已完成", len(app.list_frame.winfo_children()) == 1)

    # 4 逾期判定
    db.clear_all()
    past = datetime.now() - timedelta(hours=2)
    db.add_todo("超时项", "", past)
    db.add_todo("即将到期项", "", datetime.now() + timedelta(minutes=10))
    items = db.list_todos()
    statuses = {t["title"]: rem.status_of(t, datetime.now(), 30) for t in items}
    check("逾期状态", statuses["超时项"] == rem.OVERDUE)
    check("临期状态", statuses["即将到期项"] == rem.SOON)
    due = [t for t in items if rem.needs_remind(t, datetime.now(), 30)]
    check("需要提醒的条数", len(due) == 2)

    # 5 提醒弹窗
    app.set_filter("全部")
    app.check_and_remind(manual=True)
    win = app._reminder_window
    check("提醒弹窗创建", win is not None and win.winfo_exists() == 1)
    if win:
        win._complete_all()
    check("全部标为完成", all(t["finished"] for t in db.list_todos()))

    # 5b 周期任务
    db.clear_all()
    from core import repeat as rpt  # noqa: PLC0415

    now = datetime.now()
    first = rpt.next_occurrence(rpt.WORKDAY, "06:00", 0, now)
    rid = db.add_todo("工作日日报", "", first, rpt.WORKDAY, "06:00", 0)
    check("工作日跳过周末", first > now and first.weekday() < 5)
    rolled, nxt = db.complete_or_roll(rid)
    check("周期任务滚到下一次", rolled and nxt is not None and nxt > first
          and db.get_todo(rid)["finished"] is False)
    weekly = rpt.next_occurrence(rpt.WEEKLY, "18:00", 4, now)
    check("每周落在指定星期", weekly.weekday() == 4 and weekly > now)
    check("周期标签", rpt.label(rpt.WORKDAY, "06:00") == "工作日 06:00")
    db.add_todo("删除用待办", "", now + timedelta(hours=1))

    # 5c 快速添加周期任务（统一时间入口）
    db.clear_all()
    app.set_filter("全部")
    app._apply_schedule("workday", rpt.next_occurrence(rpt.WORKDAY, "09:00", 0, now), "09:00", 0)
    app.quick_entry.delete(0, "end")
    app.quick_entry.insert(0, "快速周期")
    app._quick_add()
    quick = db.list_todos()[0] if db.list_todos() else {}
    check("快速添加工作日任务",
          quick.get("repeat") == "workday" and quick.get("clock") == "09:00"
          and quick["due"].weekday() < 5)
    app._apply_schedule("", now + timedelta(hours=3), "", 0)
    check("入口文案回落到单次", app._schedule_text().startswith("单次 ·"))

    # 5d 统一时间弹窗：默认单次，切到每周带出星期
    picked = {}
    dlg = ScheduleDialog(app, "", now + timedelta(hours=2), "09:00", 0,
                         lambda *a: picked.setdefault("args", a))
    app.update()
    check("时间弹窗默认单次", dlg.mode == "" and dlg.single.winfo_ismapped() == 1)
    dlg.set_mode("weekly")
    app.update()
    check("时间弹窗切到每周", dlg.mode == "weekly" and dlg.cycle.week_row.winfo_ismapped() == 1)
    dlg._submit()
    app.update()
    args = picked.get("args") or ()
    check("时间弹窗能设每周", len(args) == 4 and args[0] == "weekly" and args[2] == "09:00")

    # 5e 编辑弹窗保存周期
    captured = {}
    dlg = EditorDialog(app, lambda *a: captured.setdefault("args", a))
    dlg.title_entry.delete(0, "end")
    dlg.title_entry.insert(0, "弹窗周期")
    dlg.set_mode("weekly")
    dlg._submit()
    app.update()
    args = captured.get("args") or ()
    check("编辑弹窗保存周期", len(args) == 7 and args[3] == "weekly" and args[4] == "09:00")
    check("编辑弹窗默认常规", len(args) == 7 and args[6] == "normal")

    # 5f 编辑弹窗能改成疯狂
    captured = {}
    dlg = EditorDialog(app, lambda *a: captured.setdefault("args", a))
    dlg.title_entry.insert(0, "弹窗全屏")
    dlg.mode_fields.set("crazy")
    dlg._submit()
    app.update()
    args = captured.get("args") or ()
    check("编辑弹窗可选疯狂", len(args) == 7 and args[6] == "crazy")

    # 5g 提醒按任务自己的模式分流
    db.clear_all()
    now = datetime.now()
    db.add_todo("常规项", "", now + timedelta(minutes=5))
    db.add_todo("全屏项", "", now + timedelta(minutes=5), mode="crazy")
    app._snooze.clear()
    app.check_and_remind(manual=True)
    normal_win, crazy_win = app._reminder_window, app._crazy_window
    check("两种模式各开一个窗", normal_win is not None and crazy_win is not None)
    check("常规窗只放常规项",
          normal_win is not None and [t["title"] for t in normal_win.items.values()] == ["常规项"])
    check("全屏窗只放全屏项",
          crazy_win is not None and [t["title"] for t in crazy_win.items.values()] == ["全屏项"])
    if crazy_win is not None:  # 让全屏窗真的走完 _go_fullscreen 再关，避免留下迟到的回调
        import time  # noqa: PLC0415

        end = time.time() + 0.3
        while time.time() < end:
            app.update()
    for win in (normal_win, crazy_win):
        if win is not None:
            win._close_quiet()
    app.update()
    # 5h 快速添加默认常规，可切成疯狂
    db.clear_all()
    app._set_quick_mode("normal")
    app.quick_entry.delete(0, "end")
    app.quick_entry.insert(0, "快速常规")
    app._quick_add()
    check("快速添加默认常规", db.list_todos()[0]["mode"] == "normal")
    app._set_quick_mode("crazy")
    app.quick_entry.delete(0, "end")
    app.quick_entry.insert(0, "快速全屏")
    app._quick_add()
    check("快速添加可选疯狂", db.list_todos()[0]["mode"] == "crazy")
    app._set_quick_mode("normal")

    # 6 删除
    db.clear_all()
    db.add_todo("删除用待办A", "", datetime.now() + timedelta(hours=1))
    db.add_todo("删除用待办B", "", datetime.now() + timedelta(hours=2))
    t = db.list_todos()[0]
    app._delete_todo(t)
    check("删除待办", len(db.list_todos()) == 1)

    # 7 配置读写
    db.set_config("advance_minutes", "60")
    check("配置读写", db.get_int("advance_minutes") == 60)

    # 8 开机自启：开发环境绝不能把解释器路径写进注册表
    import winreg  # noqa: PLC0415

    def run_value():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, autostart.RUN_KEY) as key:
                return winreg.QueryValueEx(key, autostart.VALUE_NAME)[0]
        except OSError:
            return None

    autostart.disable()
    autostart.enable()
    value = run_value()
    if autostart.launch_command() is None:
        ok = value is None
    else:
        ok = bool(value) and "python" not in value.lower()
    autostart.disable()
    check("开机自启不写开发路径", ok)

    # 9 备份导出
    path = os.path.join(os.environ["TEMP"], "smoke_backup.json")
    db.backup_json(path)
    check("导出备份", os.path.exists(path) and os.path.getsize(path) > 2)

    # 10 时间格式
    now = datetime.now()
    check("时间展示", rem.fmt_due(now + timedelta(days=1), now).startswith("明天"))

    db.clear_all()
    log("--- done ---")
    LOG.close()
    app.quit()


app.after(800, run)
app.mainloop()
