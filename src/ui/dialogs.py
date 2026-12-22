"""通用弹窗基类 + 截止时间 / 周期规则录入 + 新增编辑弹窗。"""
from datetime import datetime, timedelta

import customtkinter as ctk

from core import db
from core import repeat
from core import reminder as rem
from core.paths import ICON_PATH
from ui import theme
from ui.widgets import PillButton


class ModalDialog(ctk.CTkToplevel):
    """居中、无缩放、ESC 关闭的轻量弹窗。"""

    def __init__(self, master, title: str, width: int, height: int):
        super().__init__(master)
        # 关闭 CTk 的 Windows 标题栏着色（内部会 withdraw 窗口，使弹窗被挂起）
        self._deactivate_windows_window_header_manipulation = True
        self.withdraw()
        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=theme.BG)
        self.transient(master)
        self._dlg_width, self._dlg_height = width, height
        try:
            self.iconbitmap(ICON_PATH)
        except Exception:
            pass
        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

    def show(self) -> None:
        self.update_idletasks()
        if not self._dlg_height:
            try:
                self._dlg_height = int(self.winfo_reqheight() / self._get_window_scaling()) + 4
            except Exception:
                self._dlg_height = 400
        parent = self.master
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = max(parent.winfo_width(), 400), max(parent.winfo_height(), 300)
        x = px + (pw - self._dlg_width) // 2
        y = py + (ph - self._dlg_height) // 3
        try:
            scale = self._get_window_scaling()
        except Exception:
            scale = 1.0
        max_x = int(self.winfo_screenwidth() / scale) - self._dlg_width - 24
        max_y = int(self.winfo_screenheight() / scale) - self._dlg_height - 60
        x = max(0, min(x, max_x))
        y = max(0, min(y, max_y))
        self.geometry(f"{self._dlg_width}x{self._dlg_height}+{x}+{y}")
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(250, lambda: self.attributes("-topmost", False))
        try:
            self.grab_set()
        except Exception:
            pass
        self.focus_force()
        self.after(90, self._fit_height)

    def _fit_height(self) -> None:
        """内容比设定高度更高时自动加高，避免按钮被切掉。"""
        try:
            self.update_idletasks()
            required = self.winfo_reqheight()
            current = self.winfo_height()
            if required > current + 2:
                scale = self._get_window_scaling()
                height = int(required / scale) + 4
                screen_h = int(self.winfo_screenheight() / scale)
                y = min(self.winfo_y(), max(0, screen_h - height - 48))
                self.geometry(f"{self._dlg_width}x{height}+{self.winfo_x()}+{y}")
        except Exception:
            pass

    def on_cancel(self) -> None:
        try:
            self.grab_release()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass

    def _safe_submit(self, func, *args) -> bool:
        """提交动作出错时不要静默失败：留在弹窗上把错误显示出来。"""
        try:
            func(*args)
            return True
        except Exception as exc:  # noqa: BLE001
            import traceback

            traceback.print_exc()
            try:
                self.error.configure(text=f"保存失败：{exc}")
            except Exception:
                pass
            return False


def default_due() -> datetime:
    """没指定时间时给一个合理的默认值：两小时后；深夜就顺延到次日九点。"""
    now = datetime.now()
    base = (now + timedelta(hours=2)).replace(minute=0, second=0, microsecond=0)
    if base.hour >= 22 or base.hour < 7:
        base = (now + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    return base


def _chip_width(text: str) -> int:
    """按中英文宽度估算按钮宽度，避免预设标签被截断。"""
    return sum(13 if ord(ch) > 127 else 7 for ch in text) + 18


def _chip(parent, text: str, command, selected: bool = False, width: int | None = None,
          height: int = 26):
    """轻量胶囊按钮：未选中白底灰字，选中主色底白字。"""
    return PillButton(
        parent, text, command=command, width=width or _chip_width(text), height=height,
        bg=theme.ACCENT if selected else theme.CARD,
        fg="#FFFFFF" if selected else theme.ACCENT_TEXT,
        hover_bg=theme.ACCENT_HOVER if selected else "#E0EBE3",
        radius=height // 2, size=11, bold=selected, padx=10,
    )


class ModeFields(ctk.CTkFrame):
    """提醒方式：常规 / 疯狂。只决定这一条待办怎么提醒，默认常规。"""

    OPTIONS = (("常规", db.MODE_NORMAL), ("疯狂", db.MODE_CRAZY))

    def __init__(self, master, mode: str = db.DEFAULT_REMINDER_MODE):
        super().__init__(master, fg_color="transparent")
        self._mode = db.normalize_mode(mode)
        ctk.CTkLabel(self, text="提醒方式", width=58, anchor="w", text_color=theme.ON_DARK_SOFT,
                     font=theme.font(13)).pack(side="left")
        self.buttons: dict[str, object] = {}
        for text, value in self.OPTIONS:
            btn = _chip(self, text, lambda v=value: self.set(v), width=_chip_width(text), height=26)
            btn.pack(side="left", padx=(0, 6))
            self.buttons[value] = btn
        self.hint = ctk.CTkLabel(self, text="", text_color=theme.ON_DARK_DIM, anchor="w",
                                 font=theme.font(11))
        self.hint.pack(side="left", padx=(6, 0))
        self._style()
    def set(self, mode: str) -> None:
        self._mode = db.normalize_mode(mode)
        self._style()

    def get(self) -> str:
        return self._mode

    def _style(self) -> None:
        for value, btn in self.buttons.items():
            selected = value == self._mode
            btn.set_style(bg=theme.ACCENT if selected else theme.CARD,
                          fg="#FFFFFF" if selected else theme.ACCENT_TEXT,
                          hover_bg=theme.ACCENT_HOVER if selected else "#E0EBE3",
                          bold=selected)
        self.hint.configure(text="全屏铺满，必须处理才关掉" if self._mode == db.MODE_CRAZY
                            else "浮窗提醒，可以稍后再来")


class DateTimeFields(ctk.CTkFrame):
    """日期 + 时间输入，带快捷预设（一次性任务）。"""

    PRESETS = (
        ("今天 18:00", 0, "18:00"),
        ("今晚 22:00", 0, "22:00"),
        ("明天 09:00", 1, "09:00"),
        ("后天 09:00", 2, "09:00"),
        ("一周后", 7, "09:00"),
    )

    def __init__(self, master, initial: datetime | None = None):
        super().__init__(master, fg_color="transparent")
        initial = initial or default_due()

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x")
        ctk.CTkLabel(row, text="截止", width=44, anchor="w", text_color=theme.ON_DARK_SOFT,
                     font=theme.font(13)).pack(side="left")
        self.date_entry = theme.entry(row, "2026-12-20", height=36, width=118)
        self.date_entry.pack(side="left", padx=(0, 8))
        self.time_entry = theme.entry(row, "20:00", height=36, width=84)
        self.time_entry.pack(side="left")

        chips = ctk.CTkFrame(self, fg_color="transparent")
        chips.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(chips, text="", width=44).pack(side="left")
        for text, days, clock in self.PRESETS:
            _chip(chips, text, lambda d=days, c=clock: self._apply_preset(d, c),
                  width=_chip_width(text), height=26).pack(side="left", padx=(0, 6))

        self.hint = ctk.CTkLabel(self, text="", text_color=theme.DANGER, font=theme.font(11),
                                 anchor="w", height=16)
        self.hint.pack(fill="x", pady=(6, 0))
        self.set(initial)

    def _apply_preset(self, days: int, clock: str) -> None:
        target = (datetime.now() + timedelta(days=days)).date()
        self.set(datetime.combine(target, datetime.strptime(clock, "%H:%M").time()))

    def set(self, value: datetime) -> None:
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, value.strftime("%Y-%m-%d"))
        self.time_entry.delete(0, "end")
        self.time_entry.insert(0, value.strftime("%H:%M"))
        self.hint.configure(text="")

    def get(self) -> datetime | None:
        date_text = self.date_entry.get().strip().replace("/", "-").replace(".", "-")
        time_text = self.time_entry.get().strip().replace("：", ":")
        try:
            date_value = datetime.strptime(date_text, "%Y-%m-%d").date()
        except ValueError:
            self.hint.configure(text="日期格式应为 2026-12-20")
            return None
        try:
            time_value = datetime.strptime(time_text, "%H:%M").time()
        except ValueError:
            self.hint.configure(text="时间格式应为 20:00")
            return None
        self.hint.configure(text="")
        return datetime.combine(date_value, time_value)


class RepeatFields(ctk.CTkFrame):
    """周期规则录入：每天 / 每周 / 工作日 + 具体时间。"""

    CLOCK_PRESETS = ("06:00", "08:00", "09:00", "12:00", "18:00", "22:00")

    def __init__(self, master, initial_clock: str = "09:00", weekday: int = 0, on_change=None):
        super().__init__(master, fg_color="transparent")
        self.weekday = weekday
        self.on_change_callback = on_change

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x")
        ctk.CTkLabel(row, text="时间", width=44, anchor="w", text_color=theme.ON_DARK_SOFT,
                     font=theme.font(13)).pack(side="left")
        self.time_entry = theme.entry(row, "09:00", height=36, width=84)
        self.time_entry.pack(side="left", padx=(0, 10))
        self.chips = ctk.CTkFrame(row, fg_color="transparent")
        self.chips.pack(side="left")
        self.clock_buttons: list = []
        for clock in self.CLOCK_PRESETS:
            btn = _chip(self.chips, clock, lambda c=clock: self.set_clock(c),
                        width=_chip_width(clock), height=26)
            btn.pack(side="left", padx=(0, 6))
            self.clock_buttons.append(btn)

        self.week_row = ctk.CTkFrame(self, fg_color="transparent")
        ctk.CTkLabel(self.week_row, text="星期", width=44, anchor="w", text_color=theme.ON_DARK_SOFT,
                     font=theme.font(13)).pack(side="left")
        self.week_buttons: list = []
        for index, name in enumerate(repeat.WEEKDAY_SHORT):
            btn = _chip(self.week_row, name, lambda i=index: self.set_weekday(i),
                        width=38, height=26)
            btn.pack(side="left", padx=(0, 6))
            self.week_buttons.append(btn)

        self.hint = ctk.CTkLabel(self, text="", text_color=theme.DANGER, font=theme.font(11),
                                 anchor="w", height=16)
        self.hint.pack(fill="x", pady=(6, 0))

        self.set_clock(initial_clock)
        self.set_weekday(weekday)
        self.time_entry.bind("<KeyRelease>", lambda e: self._notify())

    # ------------------------------------------------------------ 交互
    def _notify(self) -> None:
        self._style_chips()
        if callable(self.on_change_callback):
            self.on_change_callback()

    def set_clock(self, clock: str) -> None:
        self.time_entry.delete(0, "end")
        self.time_entry.insert(0, clock)
        self.hint.configure(text="")
        self._notify()

    def get_clock(self) -> str | None:
        text = self.time_entry.get().strip().replace("：", ":")
        try:
            datetime.strptime(text, "%H:%M")
        except ValueError:
            self.hint.configure(text="时间格式应为 06:00")
            return None
        self.hint.configure(text="")
        return text

    def set_weekday(self, index: int) -> None:
        self.weekday = index % 7
        self._notify()

    def show_weekdays(self, visible: bool) -> None:
        if visible:
            self.week_row.pack(fill="x", pady=(8, 0), after=self.chips.master)
        else:
            self.week_row.pack_forget()

    def _style_chips(self) -> None:
        current = self.time_entry.get().strip().replace("：", ":")
        for btn, clock in zip(self.clock_buttons, self.CLOCK_PRESETS):
            selected = clock == current
            btn.set_style(bg=theme.ACCENT if selected else theme.CARD,
                          fg="#FFFFFF" if selected else theme.ACCENT_TEXT,
                          hover_bg=theme.ACCENT_HOVER if selected else "#E0EBE3",
                          bold=selected)
        for index, btn in enumerate(self.week_buttons):
            selected = index == self.weekday
            btn.set_style(bg=theme.ACCENT if selected else theme.CARD,
                          fg="#FFFFFF" if selected else theme.ACCENT_TEXT,
                          hover_bg=theme.ACCENT_HOVER if selected else "#E0EBE3",
                          bold=selected)


class ScheduleDialog(ModalDialog):
    """快速添加时统一设提醒：单次 / 每天 / 每周 / 工作日，一次点完。"""

    MODES = repeat.RULES

    def __init__(self, master, rule: str, due: datetime, clock: str, weekday: int, on_submit):
        super().__init__(master, "提醒时间", 560, 330)
        self.on_submit = on_submit
        self.mode = rule

        body = ctk.CTkFrame(self, fg_color="transparent", height=1)
        body.pack(fill="x", padx=24, pady=(18, 8))
        self._body = body

        ctk.CTkLabel(body, text="什么时候提醒", text_color=theme.ON_DARK, anchor="w",
                     font=theme.font(15, "bold")).pack(fill="x")
        ctk.CTkLabel(body, text="选一种方式，再定具体时间；选「每天 / 每周 / 工作日」就是周期提醒。",
                     text_color=theme.ON_DARK_SOFT, anchor="w", justify="left",
                     font=theme.font(11)).pack(fill="x", pady=(2, 10))

        seg = ctk.CTkFrame(body, fg_color=theme.FIELD, corner_radius=9)
        seg.pack(fill="x", pady=(0, 12))
        self.mode_buttons: dict = {}
        for value, text in self.MODES:
            btn = PillButton(seg, text, command=lambda v=value: self.set_mode(v),
                             width=76, height=30, radius=7, size=12, padx=8)
            btn.pack(side="left", padx=3, pady=3)
            self.mode_buttons[value] = btn

        self.fields = ctk.CTkFrame(body, fg_color="transparent")
        self.fields.pack(fill="x")

        self.single = DateTimeFields(self.fields, due)
        self.cycle = RepeatFields(self.fields, clock, weekday, on_change=self._update_preview)

        self.preview = ctk.CTkLabel(body, text="", text_color=theme.ON_DARK_DIM,
                                    font=theme.font(11), anchor="w", height=16)
        self.preview.pack(fill="x", pady=(6, 0))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=24, pady=(0, 16))
        self._footer = footer
        PillButton(footer, "确定", command=self._submit, width=88, height=36, bg=theme.ACCENT,
                   fg="#FFFFFF", hover_bg=theme.ACCENT_HOVER, size=13, bold=True).pack(side="right")
        PillButton(footer, "取消", command=self.on_cancel, width=76, height=36, bg="#ECF3EE",
                   fg=theme.TEXT, hover_bg="#E0EBE3", size=13).pack(side="right", padx=(0, 10))

        self.set_mode(self.mode, resize=False)
        self.show()

    # ------------------------------------------------------------ 状态
    def set_mode(self, mode: str, resize: bool = True) -> None:
        self.mode = mode
        for value, btn in self.mode_buttons.items():
            selected = value == mode
            btn.set_style(
                bg=theme.CARD if selected else theme.FIELD,
                fg=theme.ACCENT_TEXT if selected else theme.SUB,
                hover_bg=theme.CARD if selected else "#E0EBE3",
                bold=selected,
                border=theme.ACCENT if selected else theme.FIELD,
                border_width=1,
            )
        if mode == "":
            self.cycle.pack_forget()
            self.single.pack(fill="x")
        else:
            self.single.pack_forget()
            self.cycle.pack(fill="x")
            self.cycle.show_weekdays(mode == repeat.WEEKLY)
        self._update_preview()
        if resize:
            self.after(25, self._apply_mode_height)

    def _update_preview(self) -> None:
        label = getattr(self, "preview", None)
        if label is None:
            return
        now = datetime.now()
        if self.mode == "":
            due = self.single.get()
            if due is None:
                label.configure(text="")
                return
            text = f"到点提醒：{rem.fmt_due(due, now)}"
        else:
            clock = self.cycle.time_entry.get().strip().replace("：", ":")
            try:
                datetime.strptime(clock, "%H:%M")
            except ValueError:
                label.configure(text="")
                return
            nxt = repeat.next_occurrence(self.mode, clock, self.cycle.weekday, now)
            text = f"下次提醒：{rem.fmt_due(nxt, now)}"
        label.configure(text=text)

    def _apply_mode_height(self) -> None:
        """切到每周时多一行星期，把窗口高度贴合内容。"""
        try:
            self.update_idletasks()
            scale = self._get_window_scaling()
            need = (self._body.winfo_reqheight() + self._footer.winfo_reqheight()) / scale
            height = int(need) + 48
            if height == self._dlg_height:
                return
            self._dlg_height = height
            self.geometry(f"{self._dlg_width}x{height}+{self.winfo_x()}+{self.winfo_y()}")
        except Exception:
            pass

    def _submit(self) -> None:
        if self.mode == "":
            due = self.single.get()
            if due is None:
                return
            self.on_submit("", due, "", 0)
        else:
            clock = self.cycle.get_clock()
            if clock is None:
                return
            due = repeat.next_occurrence(self.mode, clock, self.cycle.weekday, datetime.now())
            self.on_submit(self.mode, due, clock, self.cycle.weekday)
        self.on_cancel()


class EditorDialog(ModalDialog):
    """新增 / 编辑待办：一次性 + 周期。"""

    MODES = repeat.RULES

    def __init__(self, master, on_submit, todo: dict | None = None):
        super().__init__(master, "编辑待办" if todo else "新增待办", 560, 340)
        self.on_submit = on_submit
        self.todo = todo
        self.mode = (todo or {}).get("repeat") or ""

        body = ctk.CTkFrame(self, fg_color="transparent", height=1)
        body.pack(fill="x", padx=24, pady=(18, 8))
        self._body = body

        ctk.CTkLabel(body, text="待办事项", text_color=theme.ON_DARK, anchor="w",
                     font=theme.font(16, "bold")).pack(fill="x")
        ctk.CTkLabel(body, text="写清楚要做的事和时间，到点我会提醒你。",
                     text_color=theme.ON_DARK_SOFT, font=theme.font(11), anchor="w").pack(fill="x", pady=(2, 12))

        self.title_entry = theme.entry(body, "例如：整理项目周报", height=38)
        self.title_entry.pack(fill="x")

        self.remark_entry = theme.entry(body, "备注（可选）", height=36)
        self.remark_entry.pack(fill="x", pady=(10, 12))

        # 规则分段：单次 / 每天 / 每周 / 工作日
        seg = ctk.CTkFrame(body, fg_color=theme.FIELD, corner_radius=9)
        seg.pack(fill="x", pady=(0, 12))
        self.mode_buttons: dict = {}
        for value, text in self.MODES:
            btn = PillButton(seg, text, command=lambda v=value: self.set_mode(v),
                             width=62, height=28, radius=7, size=12, padx=8)
            btn.pack(side="left", padx=3, pady=3)
            self.mode_buttons[value] = btn

        self.fields = ctk.CTkFrame(body, fg_color="transparent")
        self.fields.pack(fill="x")

        self.mode_fields = ModeFields(body, (todo or {}).get("mode") or db.DEFAULT_REMINDER_MODE)
        self.mode_fields.pack(fill="x", pady=(10, 0))

        self.single = DateTimeFields(self.fields, todo["due"] if todo else None)
        clock = (todo or {}).get("clock") or "09:00"
        weekday = (todo or {}).get("weekday") or 0
        self.cycle = RepeatFields(self.fields, clock, weekday, on_change=self._update_preview)

        self.preview = ctk.CTkLabel(body, text="", text_color=theme.ON_DARK_DIM,
                                    font=theme.font(11), anchor="w", height=16)
        self.preview.pack(fill="x", pady=(6, 0))

        self.error = ctk.CTkLabel(body, text="", text_color=theme.DANGER, font=theme.font(11),
                                  anchor="w", height=16)
        self.error.pack(fill="x", pady=(4, 0))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=24, pady=(0, 18))
        self._footer = footer
        PillButton(footer, "保存", command=self._submit, width=88, height=36, bg=theme.ACCENT, fg="#FFFFFF", hover_bg=theme.ACCENT_HOVER, size=13, bold=True).pack(side="right")
        PillButton(footer, "取消", command=self.on_cancel, width=76, height=36, bg="#ECF3EE", fg=theme.TEXT, hover_bg="#E0EBE3", size=13).pack(side="right", padx=(0, 10))

        if todo:
            self.title_entry.insert(0, todo["title"])
            self.remark_entry.insert(0, todo["remark"])

        self.set_mode(self.mode, resize=False)
        self.show()
        self.title_entry.focus_set()
        self.title_entry.bind("<Return>", lambda e: self._submit())

    # ------------------------------------------------------------ 状态
    def _update_preview(self) -> None:
        label = getattr(self, "preview", None)
        if label is None:
            return
        if self.mode == "":
            label.configure(text="")
            return
        text = self.cycle.time_entry.get().strip().replace("：", ":")
        try:
            datetime.strptime(text, "%H:%M")
        except ValueError:
            label.configure(text="")
            return
        nxt = repeat.next_occurrence(self.mode, text, self.cycle.weekday, datetime.now())
        label.configure(text=f"下次提醒：{rem.fmt_due(nxt, datetime.now())}")

    def set_mode(self, mode: str, resize: bool = True) -> None:
        self.mode = mode
        for value, btn in self.mode_buttons.items():
            selected = value == mode
            btn.set_style(
                bg=theme.CARD if selected else theme.FIELD,
                fg=theme.ACCENT_TEXT if selected else theme.SUB,
                hover_bg=theme.CARD if selected else "#E0EBE3",
                bold=selected,
                border=theme.ACCENT if selected else theme.FIELD,
                border_width=1,
            )
        if mode == "":
            self.cycle.pack_forget()
            self.single.pack(fill="x")
            self.preview.pack_forget()
        else:
            self.single.pack_forget()
            self.cycle.pack(fill="x")
            self.cycle.show_weekdays(mode == repeat.WEEKLY)
            self.preview.pack(fill="x", pady=(6, 0), before=self.error)
        self._update_preview()
        if resize:
            self.after(25, self._apply_mode_height)

    def _apply_mode_height(self) -> None:
        """按当前录入方式贴合高度：切到每周变高，切回单次变矮。"""
        try:
            self.update_idletasks()
            scale = self._get_window_scaling()
            need = (self._body.winfo_reqheight() + self._footer.winfo_reqheight()) / scale
            height = int(need) + 44 + 6  # 上下留白 + 一点余量
            if height == self._dlg_height:
                return
            self._dlg_height = height
            self.geometry(f"{self._dlg_width}x{height}+{self.winfo_x()}+{self.winfo_y()}")
        except Exception:
            pass

    def _submit(self) -> None:
        title = self.title_entry.get().strip()
        if not title:
            self.error.configure(text="先给这件事起个名字")
            self.title_entry.focus_set()
            return

        mode = self.mode_fields.get()
        if self.mode == "":
            due = self.single.get()
            if due is None:
                return
            if not self._safe_submit(self.on_submit, title, self.remark_entry.get().strip(),
                                     due, "", "", 0, mode):
                return
        else:
            clock = self.cycle.get_clock()
            if clock is None:
                return
            weekday = self.cycle.weekday
            due = repeat.next_occurrence(self.mode, clock, weekday, datetime.now())
            if not self._safe_submit(self.on_submit, title, self.remark_entry.get().strip(),
                                     due, self.mode, clock, weekday, mode):
                return
        self.on_cancel()
