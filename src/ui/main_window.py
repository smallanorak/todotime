"""主窗口 + 托盘 + 提醒调度。"""
import os
import queue
import threading
import winsound
from datetime import datetime, timedelta
from tkinter import messagebox

import customtkinter as ctk

from core import autostart, db
from core import reminder as rem
from core import repeat
from core.paths import ICON_PATH
from core.version import APP_VERSION
from ui import theme
from ui.crazy_reminder import CrazyReminder
from ui.dialogs import EditorDialog, ScheduleDialog, default_due
from ui.reminder_window import ReminderWindow
from ui.settings_window import SettingsWindow
from ui.todo_card import TodoCard
from ui.widgets import PillButton
from ui.tray import Tray

FILTERS = ("全部", "未完成", "已完成")


class App(ctk.CTk):
    def __init__(self, silent: bool = False):
        super().__init__()
        db.init()
        theme.apply_globals()

        self.silent = silent
        self.filter = "全部"
        self._queue: "queue.Queue" = queue.Queue()
        self._reminder_window = None
        self._crazy_window = None
        self._toast_window = None
        self._tray: Tray | None = None
        self.report_callback_exception = self._log_callback_error

        self.title(f"TodoTime {APP_VERSION}")
        self.geometry("780x620")
        self.minsize(700, 540)
        self.configure(fg_color=theme.BG)
        try:
            self.iconbitmap(ICON_PATH)
        except Exception:
            pass

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_header()
        self._build_filter()
        self._build_quick_add()
        self._build_list()
        self._build_footer()

        self.protocol("WM_DELETE_WINDOW", self._on_close_button)
        self.bind("<FocusIn>", lambda e: self.refresh())
        self.bind("<Control-n>", lambda e: self._focus_quick_add())

        self._start_tray()
        autostart.sync(db.get_bool("auto_start"))

        self.refresh()
        self.after(120, self._pump)
        self._schedule_tick()
        # 无论静默启动还是手动打开，启动后都立即检查一次待办，避免等首个轮询周期
        self.after(350, lambda: self.check_and_remind(manual=False))

        if silent:
            self.withdraw()
        else:
            self.after(200, self._focus_quick_add)

    # ------------------------------------------------------------ 界面
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 6))
        header.grid_columnconfigure(1, weight=1)

        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(brand, text="TodoTime", text_color=theme.ON_DARK,
                     font=theme.font(20, "bold")).pack(side="left")
        ctk.CTkLabel(brand, text="本地待办 · 到期提醒", text_color=theme.ON_DARK_SOFT,
                     font=theme.font(11)).pack(side="left", padx=(10, 0), pady=(4, 0))

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=2, sticky="e")
        PillButton(actions, "提醒", command=lambda: self.check_and_remind(manual=True),
                   width=56, height=30, radius=8, size=12, bg=theme.BG, fg=theme.ON_DARK_SOFT,
                   hover_bg="#AECDB5").pack(side="left")
        PillButton(actions, "设置", command=self.open_settings,
                   width=56, height=30, radius=8, size=12, bg=theme.BG, fg=theme.ON_DARK_SOFT,
                   hover_bg="#AECDB5").pack(side="left", padx=(4, 0))
        PillButton(actions, "退出", command=self.quit_app,
                   width=56, height=30, radius=8, size=12, bg=theme.BG, fg=theme.ON_DARK_SOFT,
                   hover_bg="#AECDB5").pack(side="left", padx=(4, 0))

    def _build_filter(self) -> None:
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", padx=24, pady=(6, 10))
        self.tab_buttons: dict[str, PillButton] = {}
        for name in FILTERS:
            btn = PillButton(row, name, command=lambda n=name: self.set_filter(n),
                             width=64, height=30, radius=8, size=12, bg=theme.BG,
                             fg=theme.ON_DARK_SOFT, hover_bg="#AECDB5")
            btn.pack(side="left", padx=(0, 6))
            self.tab_buttons[name] = btn
        self._style_tabs()

    def _build_quick_add(self) -> None:
        card = ctk.CTkFrame(self, fg_color=theme.CARD, corner_radius=10,
                            border_width=1, border_color=theme.LINE)
        card.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 12))
        card.grid_columnconfigure(0, weight=1)

        self.quick_entry = theme.entry(card, "写下要做的事，回车添加", height=38)
        self.quick_entry.grid(row=0, column=0, sticky="ew", padx=(14, 8), pady=12)
        self.quick_entry.bind("<Return>", lambda e: self._quick_add())

        self.quick_rule = ""              # "" 一次性 / daily / weekly / workday
        self.quick_clock = "09:00"
        self.quick_weekday = 0
        self.quick_due = self._default_due()

        # 提醒方式：这条待办用哪种提醒，默认常规
        mode_box = ctk.CTkFrame(card, fg_color=theme.FIELD, corner_radius=9)
        mode_box.grid(row=0, column=1, padx=(0, 8))
        self.quick_mode_buttons: dict[str, PillButton] = {}
        for text, value in (("常规", db.MODE_NORMAL), ("疯狂", db.MODE_CRAZY)):
            btn = PillButton(mode_box, text, command=lambda v=value: self._set_quick_mode(v),
                             width=44, height=28, radius=7, size=11, padx=6)
            btn.pack(side="left", padx=2, pady=2)
            self.quick_mode_buttons[value] = btn
        self.quick_mode = db.DEFAULT_REMINDER_MODE
        self._style_quick_mode()

        self.schedule_chip = PillButton(
            card, "", command=self._pick_schedule, width=170, height=34, radius=9, size=12,
            bg="#DCEBDF", fg=theme.ACCENT_TEXT, hover_bg="#CDE1D2", bold=True,
            border="#C3D9C7", border_width=1,
        )
        self.schedule_chip.grid(row=0, column=2, padx=(0, 8))
        self._sync_schedule()

        PillButton(card, "添加", command=self._quick_add, width=62, height=36, radius=8,
                   size=13, bg=theme.ACCENT, fg="#FFFFFF", hover_bg=theme.ACCENT_HOVER,
                   bold=True).grid(row=0, column=3, padx=(0, 14))

    def _build_list(self) -> None:
        self.list_frame = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
            scrollbar_button_color="#92B69B", scrollbar_button_hover_color="#A6C7AF",
        )
        self.list_frame.grid(row=3, column=0, sticky="nsew", padx=(16, 10))
        self.list_frame.grid_columnconfigure(0, weight=1)

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew", padx=24, pady=(8, 14))
        self.summary_label = ctk.CTkLabel(footer, text="", text_color=theme.ON_DARK_SOFT,
                                          font=theme.font(11), anchor="w")
        self.summary_label.pack(side="left")
        self.footer_hint = ctk.CTkLabel(footer, text=self._footer_hint_text(), text_color=theme.ON_DARK_DIM,
                                        font=theme.font(11))
        self.footer_hint.pack(side="right")

    def _footer_hint_text(self) -> str:
        if db.get_config("close_to_tray", "0") == "1":
            return "关闭窗口后留在托盘 · 数据只存本机"
        return "关闭窗口即退出 · 数据只存本机"

    # ------------------------------------------------------------ 列表渲染
    def refresh(self) -> None:
        if hasattr(self, "footer_hint"):
            self.footer_hint.configure(text=self._footer_hint_text())
        now = datetime.now()
        advance = db.get_int("advance_minutes")
        todos = db.list_todos()

        if self.filter == "未完成":
            visible = [t for t in todos if not t["finished"]]
        elif self.filter == "已完成":
            visible = [t for t in todos if t["finished"]]
        else:
            visible = list(todos)
        visible.sort(key=lambda t: rem.sort_key(t, now, advance))

        for child in self.list_frame.winfo_children():
            child.destroy()

        try:  # 条目少时不显示滚动条，界面更干净
            scrollbar = self.list_frame._scrollbar
            if len(visible) > 4:
                scrollbar.grid()
            else:
                scrollbar.grid_remove()
        except Exception:
            pass

        if not visible:
            if self.filter == "已完成":
                title, hint = "还没有完成的待办", "勾掉的任务会归到这里"
            elif self.filter == "未完成":
                title, hint = "太清爽了", "当前没有未完成的待办"
            else:
                title, hint = "还没有待办", "在上面写下第一件事，设个截止时间，到点我会提醒你"
            holder = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            holder.pack(fill="both", expand=True, pady=70)
            ctk.CTkLabel(holder, text=title, text_color=theme.ON_DARK,
                         font=theme.font(14, "bold")).pack()
            ctk.CTkLabel(holder, text=hint, text_color=theme.ON_DARK_SOFT,
                         font=theme.font(11)).pack(pady=(6, 0))

        for todo in visible:
            status = rem.status_of(todo, now, advance)
            card = TodoCard(self.list_frame, todo, status, now,
                            on_toggle=self._toggle_todo,
                            on_edit=self._edit_todo,
                            on_delete=self._delete_todo)
            card.pack(fill="x", pady=(0, 8), padx=(4, 6))

        total = len(todos)
        open_count = sum(1 for t in todos if not t["finished"])
        overdue = sum(1 for t in todos if rem.status_of(t, now, advance) == rem.OVERDUE)
        text = f"共 {total} 项 · 未完成 {open_count}"
        if overdue:
            text += f" · 已超时 {overdue}"
        self.summary_label.configure(text=text)
        self._style_tabs()

    def _style_tabs(self) -> None:
        for name, btn in self.tab_buttons.items():
            if name == self.filter:
                btn.set_style(bg=theme.CARD, fg=theme.ACCENT_TEXT, hover_bg=theme.CARD, bold=True)
            else:
                btn.set_style(bg=theme.BG, fg=theme.ON_DARK_SOFT, hover_bg="#AECDB5", bold=False)

    # ------------------------------------------------------------ 交互
    def set_filter(self, name: str) -> None:
        self.filter = name
        self.refresh()

    def _focus_quick_add(self) -> None:
        try:
            if self.state() == "normal":
                self.quick_entry.focus_set()
        except Exception:
            pass

    def _default_due(self) -> datetime:
        return default_due()

    def _schedule_text(self) -> str:
        if self.quick_rule:
            return repeat.label(self.quick_rule, self.quick_clock, self.quick_weekday) + "  ▾"
        return f"单次 · {rem.fmt_due(self.quick_due, datetime.now())}  ▾"

    def _sync_schedule(self) -> None:
        text = self._schedule_text()
        self.schedule_chip.set_text(text)
        self.schedule_chip.resize(max(150, int(theme.text_width(text)) + 28))

    def _set_quick_mode(self, value: str) -> None:
        self.quick_mode = db.normalize_mode(value)
        self._style_quick_mode()

    def _style_quick_mode(self) -> None:
        for value, btn in self.quick_mode_buttons.items():
            selected = value == self.quick_mode
            btn.set_style(bg=theme.CARD if selected else theme.FIELD,
                          fg=theme.ACCENT_TEXT if selected else theme.SUB,
                          hover_bg=theme.CARD if selected else "#E4EFE6",
                          bold=selected,
                          border=theme.ACCENT if selected else theme.FIELD,
                          border_width=1)

    def _pick_schedule(self) -> None:
        ScheduleDialog(self, self.quick_rule, self.quick_due, self.quick_clock,
                       self.quick_weekday, self._apply_schedule)

    def _apply_schedule(self, rule: str, due: datetime, clock: str, weekday: int) -> None:
        self.quick_rule = rule
        self.quick_due = due
        if rule:
            self.quick_clock = clock
            self.quick_weekday = weekday
        self._sync_schedule()
        self.quick_entry.focus_set()

    def _quick_add(self) -> None:
        title = self.quick_entry.get().strip()
        if not title:
            self.quick_entry.focus_set()
            return
        if self.quick_rule:
            due = repeat.next_occurrence(self.quick_rule, self.quick_clock,
                                         self.quick_weekday, datetime.now())
            db.add_todo(title, "", due, self.quick_rule, self.quick_clock, self.quick_weekday,
                        mode=self.quick_mode)
            tip = f"已添加「{title}」，{repeat.label(self.quick_rule, self.quick_clock, self.quick_weekday)}"
        else:
            db.add_todo(title, "", self.quick_due, mode=self.quick_mode)
            tip = f"已添加「{title}」"
        if self.quick_mode == db.MODE_CRAZY:
            tip += "，到点全屏提醒"
        self.quick_entry.delete(0, "end")
        if not self.quick_rule:
            self.quick_due = self._default_due()
        self._sync_schedule()
        if self.filter == "已完成":
            self.filter = "全部"
        self._after_changes()
        self._toast(tip)

    def _after_changes(self) -> None:
        """数据变更后刷新列表并重新计算下一次提醒时间。"""
        self.refresh()
        self._schedule_tick()

    def _toggle_todo(self, todo: dict) -> None:
        if todo["repeat"]:  # 周期任务：勾掉的是「本次」，自动滚到下一次
            rolled, nxt = db.complete_or_roll(todo["id"])
            self._after_changes()
            if rolled and nxt is not None:
                self._toast(f"本次已完成，下次 {rem.fmt_due(nxt, datetime.now())}")
            return
        db.set_finished(todo["id"], not todo["finished"])
        self._after_changes()

    def _edit_todo(self, todo: dict) -> None:
        def submit(title, remark, due, rule, clock, weekday, mode):
            db.update_todo(todo["id"], title, remark, due, rule, clock, weekday, mode)
            self._after_changes()
            self._toast("已更新")

        EditorDialog(self, submit, todo)

    def _delete_todo(self, todo: dict) -> None:
        if not messagebox.askyesno(
                "删除待办", f"确定删除「{todo['title']}」吗？\n删除后不可撤销。"):
            return
        db.delete_todo(todo["id"])
        self._after_changes()
        self._toast(f"已删除「{todo['title']}」")

    # ------------------------------------------------------------ 设置
    def open_settings(self) -> None:
        def saved():
            self._after_changes()

        SettingsWindow(self, saved)

    # ------------------------------------------------------------ 提醒
    def _active_reminder_ids(self) -> set[int]:
        active: set[int] = set()
        for attr in ("_reminder_window", "_crazy_window"):
            window = getattr(self, attr, None)
            if window is not None:
                try:
                    if window.winfo_exists():
                        active.update(window.items.keys())
                except Exception:
                    pass
        return active

    def _open_from_reminder(self) -> None:
        self.show_window()

    def check_and_remind(self, manual: bool = False) -> None:
        now = datetime.now()
        advance = db.get_int("advance_minutes")
        active_ids = self._active_reminder_ids()
        pending = [
            t for t in db.list_todos()
            if rem.should_remind(t, now, advance) and t["id"] not in active_ids
        ]

        if not pending:
            if manual:
                self._toast("现在没有需要提醒的待办")
            self._schedule_tick()
            return

        self._play_sound()
        normal_items = [t for t in pending if t["mode"] != db.MODE_CRAZY]
        crazy_items = [t for t in pending if t["mode"] == db.MODE_CRAZY]

        if normal_items:
            if self._reminder_window is not None and self._reminder_window.winfo_exists():
                self._reminder_window.add_items(normal_items)
            else:
                self._reminder_window = ReminderWindow(
                    self, normal_items, advance,
                    on_change=self._after_changes,
                    on_open_app=self._open_from_reminder,
                    on_snooze=self._snooze_items,
                )

        if crazy_items:
            # 全屏窗只开一个：已经在提醒就把新到期的并进去，不叠两个全屏
            if self._crazy_window is not None and self._crazy_window.winfo_exists():
                self._crazy_window.add_items(crazy_items)
            else:
                self._crazy_window = CrazyReminder(
                    self, crazy_items, advance,
                    on_change=self._after_changes,
                    on_open_app=self._open_from_reminder,
                    on_snooze=self._snooze_items,
                    bg_value=db.get_config("crazy_bg", ""),
                )

        db.mark_notified([t["id"] for t in pending], now)
        self._schedule_tick()

    def _snooze_items(self, ids: list[int], minutes: int) -> None:
        until = datetime.now() + timedelta(minutes=minutes)
        for todo_id in ids:
            db.set_snooze(todo_id, until)
        self._schedule_tick()

    def _play_sound(self) -> None:
        if not db.get_bool("sound"):
            return
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass

    def _next_check_delay(self) -> float | None:
        """返回距离下一次检查的秒数；poll=0 表示关闭自动检查。"""
        poll = db.get_int("poll_minutes")
        if poll <= 0:
            return None
        now = datetime.now()
        advance = db.get_int("advance_minutes")
        heartbeat = poll * 60
        candidates = [heartbeat]
        for todo in db.list_todos():
            if todo["finished"]:
                continue
            trigger = rem.next_trigger_time(todo, now, advance, poll)
            if trigger is None:
                continue
            candidates.append(max(0.0, (trigger - now).total_seconds()))
        # 最小 0.2 秒，避免同一时刻重复调度造成忙循环
        return max(0.2, min(candidates))

    def _schedule_tick(self) -> None:
        if getattr(self, "_tick_job", None):
            try:
                self.after_cancel(self._tick_job)
            except Exception:
                pass
            self._tick_job = None
        delay = self._next_check_delay()
        if delay is not None:
            self._tick_job = self.after(int(delay * 1000), self._tick)

    def _tick(self) -> None:
        self._tick_job = None
        self.refresh()
        self.check_and_remind(manual=False)

    # ------------------------------------------------------------ 托盘 & 线程
    @staticmethod
    def _log_callback_error(exc_type, exc_value, exc_tb) -> None:
        import os
        import traceback

        from core.paths import DATA_DIR

        try:
            with open(os.path.join(DATA_DIR, "error.log"), "a", encoding="utf-8") as f:
                f.write("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
                f.write("\n")
        except Exception:
            pass

    def _start_tray(self) -> None:
        self._tray_ready = False
        try:
            self._tray = Tray(
                on_open=self._marshal(self.show_window),
                on_check=self._marshal(lambda: self.check_and_remind(manual=True)),
                on_settings=self._marshal(self.open_settings),
                on_quit=self._marshal(self.quit_app),
            )
            self._tray.start()
        except Exception:
            self._tray = None
        self.after(1500, self._verify_tray)

    def _verify_tray(self) -> None:
        """托盘没真正起来就当作没有托盘：关窗直接退出，避免窗口消失却退不掉。"""
        icon = getattr(self._tray, "icon", None)
        self._tray_ready = bool(icon is not None and getattr(icon, "visible", False))

    def _marshal(self, func):
        def wrapper(*_args):
            self._queue.put(func)
        return wrapper

    def _pump(self) -> None:
        try:
            while True:
                func = self._queue.get_nowait()
                try:
                    func()
                except Exception:
                    pass
        except queue.Empty:
            pass
        self.after(120, self._pump)

    def show_window(self) -> None:
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()
        self._after_changes()

    def _on_close_button(self) -> None:
        # 默认关窗即退出（很多人不知道该去托盘里退）；想要常驻的可在设置里打开
        if db.get_config("close_to_tray", "0") == "1" and self._tray is not None and self._tray_ready:
            self.withdraw()
            self._toast("已缩到托盘，右键托盘图标可退出；也可点右上角「退出」", parent_screen=True)
        else:
            self.quit_app()

    def quit_app(self) -> None:
        # 先兜底：无论下面哪一步卡住，进程都必须真的结束
        threading.Timer(1.2, lambda: os._exit(0)).start()
        try:
            if self._tray is not None:
                self._tray.stop()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass
        os._exit(0)

    # ------------------------------------------------------------ 轻提示
    def _toast(self, text: str, parent_screen: bool = False) -> None:
        if self._toast_window is not None:
            try:
                self._toast_window.destroy()
            except Exception:
                pass
        win = ctk.CTkToplevel(self)
        win.overrideredirect(True)
        win.configure(fg_color=theme.CARD)
        frame = ctk.CTkFrame(win, fg_color=theme.CARD, corner_radius=10, border_width=1,
                             border_color=theme.LINE)
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text=text, text_color=theme.TEXT, font=theme.font(12),
                     padx=16, pady=10).pack()
        win.update_idletasks()
        width = max(win.winfo_reqwidth(), 160)
        height = win.winfo_reqheight()
        if parent_screen:
            x = self.winfo_screenwidth() - width - 28
            y = self.winfo_screenheight() - height - 60
        else:
            x = self.winfo_rootx() + (self.winfo_width() - width) // 2
            y = self.winfo_rooty() + self.winfo_height() - height - 40
        win.geometry(f"{width}x{height}+{x}+{y}")
        win.attributes("-topmost", True)
        self._toast_window = win
        self.after(2200, lambda: self._close_toast(win))

    def _close_toast(self, win) -> None:
        try:
            win.destroy()
        except Exception:
            pass
        if self._toast_window is win:
            self._toast_window = None

