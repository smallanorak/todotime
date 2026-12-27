"""界面交互回归：编辑 / 勾选 / 删除 / 规则浮层 / 周期添加 / 退出。

用法：
    .venv315\\Scripts\\python.exe build\\verify_ui.py
结果写在 build\\verify_ui.log，全部 PASS 表示卡片按钮和弹窗都能点。
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import customtkinter as ctk

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from core import db  # noqa: E402
from ui.dialogs import EditorDialog, ScheduleDialog  # noqa: E402
from ui.main_window import App  # noqa: E402
from ui.todo_card import TodoCard  # noqa: E402
from ui.widgets import CheckSquare, PillButton, TextButton  # noqa: E402

LOG_PATH = str(ROOT / "build" / "verify_ui.log")
OUT = open(LOG_PATH, "w", encoding="utf-8")


def log(*args):
    print(*args, file=OUT, flush=True)


def walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from walk(child)


def find(root, kind, text=None):
    for w in walk(root):
        if kind == "btn" and isinstance(w, TextButton) and w.cget("text") == text:
            return w
        if kind == "chk" and isinstance(w, CheckSquare):
            return w
    return None


db.init()
db.clear_all()
db.add_todo("交互验证", "备注", datetime.now() + timedelta(hours=3))
app = App()
steps = []


def record(name, ok):
    steps.append((name, bool(ok)))
    log(("PASS " if ok else "FAIL ") + name)


def s1():
    app.refresh()
    app.update()
    card = [w for w in walk(app.list_frame) if isinstance(w, TodoCard)][0]
    find(card, "btn", "编辑").event_generate("<Button-1>", x=5, y=5)
    app.after(500, s2)


def s2():
    dlg = [w for w in walk(app) if isinstance(w, EditorDialog)]
    record("卡片编辑按钮打开弹窗", bool(dlg))
    if dlg:
        record("弹窗带出原内容", dlg[0].title_entry.get() == "交互验证")
        save = [w for w in walk(dlg[0]) if isinstance(w, PillButton) and w._text == "保存"]
        record("弹窗有保存按钮", bool(save))
        dlg[0].on_cancel()
    app.after(400, s3)


def s3():
    card = [w for w in walk(app.list_frame) if isinstance(w, TodoCard)][0]
    find(card, "chk").event_generate("<Button-1>", x=6, y=6)
    app.after(400, s4)


def s4():
    rows = db.list_todos()
    record("勾选框可完成", rows and rows[0]["finished"])
    cards = [w for w in walk(app.list_frame) if isinstance(w, TodoCard)]
    find(cards[0], "btn", "删除").event_generate("<Button-1>", x=5, y=5)
    app.after(400, s5)


def s5():
    record("删除按钮可用", len(db.list_todos()) == 0)
    app.quick_entry.insert(0, "工作日写日报")
    app.schedule_chip.event_generate("<Button-1>", x=10, y=10)
    app.update()
    dlg = [w for w in walk(app) if isinstance(w, ScheduleDialog)]
    record("快速添加能打开时间面板", bool(dlg))
    if dlg:
        btns = [w for w in walk(dlg[0]) if isinstance(w, PillButton)]
        target = [w for w in btns if w._text == "工作日"]
        if target:
            target[0].event_generate("<Button-1>", x=8, y=8)
        app.update()
        record("时间面板能切到工作日", dlg[0].mode == "workday")
        confirm = [w for w in btns if w._text == "确定"]
        if confirm:
            confirm[0].event_generate("<Button-1>", x=8, y=8)
    app.after(400, s6)


def s6():
    record("规则切换为工作日", app.quick_rule == "workday")
    record("时间按钮显示周期", "工作日" in app._schedule_text())
    app._quick_add()
    app.after(500, s7)


def s7():
    rows = db.list_todos()
    record("周期任务能添加", len(rows) == 1 and rows[0].get("repeat") == "workday"
           and rows[0].get("clock") == "09:00")
    record("周期任务默认常规提醒", rows and rows[0]["mode"] == "normal")
    app.after(300, s8)


def s8():
    app.quick_mode_buttons["crazy"].event_generate("<Button-1>", x=5, y=5)
    app.update()
    record("能切到疯狂提醒", app.quick_mode == "crazy")
    app.quick_entry.delete(0, "end")
    app.quick_entry.insert(0, "全屏提醒项")
    app._quick_add()
    app.after(400, s9)


def s9():
    rows = db.list_todos()
    target = [r for r in rows if r["title"] == "全屏提醒项"]
    record("快速添加写入疯狂模式", bool(target) and target[0]["mode"] == "crazy")
    cards = [w for w in walk(app.list_frame) if isinstance(w, TodoCard)]
    labels = []
    for card in cards:
        labels += [w for w in walk(card) if isinstance(w, ctk.CTkLabel)
                   and w.cget("text") == "全屏"]
    record("卡片标出全屏提醒", bool(labels))
    log("SUMMARY:", steps)
    log("ALL PASS:", all(ok for _, ok in steps))
    OUT.close()
    os._exit(0 if all(ok for _, ok in steps) else 1)


app.after(1200, s1)
app.mainloop()
