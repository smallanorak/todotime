"""开机 / 轮询触发的待办提醒弹窗。"""
from datetime import datetime

import customtkinter as ctk

from core import db
from core import repeat as rpt
from core import reminder as rem
from core.paths import ICON_PATH
from ui import theme
from ui.widgets import CheckSquare, PillButton

MAX_ROWS = 6


class ReminderWindow(ctk.CTkToplevel):
    def __init__(self, master, items: list[dict], advance_minutes: int,
                 on_change, on_open_app, on_snooze):
        super().__init__(master)
        # 关闭 CTk 的 Windows 标题栏着色：它会 withdraw 窗口，导致提醒窗被挂起
        self._deactivate_windows_window_header_manipulation = True
        self.withdraw()
        self.items = {t["id"]: t for t in items}
        self.advance_minutes = advance_minutes
        self.on_change = on_change
        self.on_open_app = on_open_app
        self.on_snooze = on_snooze

        self.title("待办提醒")
        self.resizable(False, False)
        self.configure(fg_color=theme.BG)
        try:
            self.iconbitmap(ICON_PATH)
        except Exception:
            pass

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 0))
        self._header = header
        self.headline = ctk.CTkLabel(header, text="", text_color=theme.ON_DARK,
                                     font=theme.font(18, "bold"), anchor="w", height=26)
        self.headline.pack(fill="x")
        self.subtitle = ctk.CTkLabel(header, text="", text_color=theme.ON_DARK_SOFT, anchor="w",
                                     font=theme.font(12), height=18)
        self.subtitle.pack(fill="x", pady=(6, 0))

        ctk.CTkFrame(self, fg_color=theme.LINE, height=1).grid(row=1, column=0, sticky="ew", padx=24, pady=(16, 0))

        self.list_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.list_frame.grid(row=2, column=0, sticky="ew", padx=22, pady=(6, 0))
        self.list_frame.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=24, pady=(10, 20))
        self._footer = footer
        PillButton(footer, "稍后提醒 30 分钟", command=self._snooze_all, width=126, height=36, radius=8,
                   size=12, bg=theme.CARD, fg=theme.ACCENT_TEXT, hover_bg="#E0EBE3",
                   border=theme.BORDER_STRONG, border_width=1).pack(side="left")
        PillButton(footer, "打开 TodoTime", command=self._open_app, width=116, height=36, radius=8,
                   size=13, bg=theme.ACCENT, fg="#FFFFFF", hover_bg=theme.ACCENT_HOVER,
                   bold=True).pack(side="right")
        PillButton(footer, "全部标为完成", command=self._complete_all, width=112, height=34, radius=8,
                   size=12, bg="#ECF3EE", fg=theme.TEXT, hover_bg="#E0EBE3").pack(side="right", padx=(0, 10))

        self.protocol("WM_DELETE_WINDOW", self._snooze_all)
        self._render()
        self.after(60, self._place)

    # ------------------------------------------------------------ 布局
    def _place(self) -> None:
        self.update_idletasks()
        try:
            scale = self._get_window_scaling()
        except Exception:
            scale = 1.0
        width = 540
        height = max(min(int(self.winfo_reqheight() / scale), 720), 300)
        screen_w = int(self.winfo_screenwidth() / scale)
        screen_h = int(self.winfo_screenheight() / scale)
        x = (screen_w - width) // 2
        y = max(int(screen_h * 0.22), 60)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(1200, lambda: self.attributes("-topmost", False))
        self.focus_force()

    def add_items(self, items: list[dict]) -> None:
        """提醒窗已打开时，把新到期的待办并进来，避免叠窗。"""
        for todo in items:
            self.items[todo["id"]] = todo
        self._render()
        self.after(20, self._place)

    def _render(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()

        now = datetime.now()
        active = [t for t in self.items.values() if not t["finished"]]
        if active:
            self.headline.configure(text=f"有 {len(active)} 项待办需要留意")
            self.subtitle.configure(text="勾掉已经做完的，其余的稍后再提醒你。")
        else:
            self.headline.configure(text="这些待办都处理完了")
            self.subtitle.configure(text="干得漂亮，今天可以轻松一点。")

        if not self.items:
            ctk.CTkLabel(self.list_frame, text="没有待处理的待办", text_color=theme.ON_DARK_SOFT,
                         font=theme.font(13)).pack(pady=30)
            return

        ordered = sorted(self.items.values(), key=lambda t: t["due"])
        hidden = max(len(ordered) - MAX_ROWS, 0)
        for todo in ordered[:MAX_ROWS]:
            status = rem.status_of(todo, now, self.advance_minutes)
            row_bg, row_border, check_border = theme.CARD, theme.LINE, "#C5D8CA"
            if status == rem.OVERDUE:
                row_bg, row_border, check_border = theme.ROW_OVERDUE, theme.ROW_OVERDUE_BORDER, "#E0A79C"
            elif status == rem.SOON:
                row_bg, row_border, check_border = theme.ROW_SOON, theme.ROW_SOON_BORDER, "#DFC96A"
            row = ctk.CTkFrame(self.list_frame, fg_color=row_bg, corner_radius=10,
                               border_width=1, border_color=row_border)
            row.pack(fill="x", pady=5, padx=6)
            row.grid_columnconfigure(1, weight=1)

            check = CheckSquare(
                row, checked=todo["finished"], command=lambda t=todo: self._toggle(t),
                size=18, box=26, border=check_border, bg=row_bg,
            )
            check.grid(row=0, column=0, rowspan=2, padx=(14, 10), pady=(14, 0), sticky="n")

            done = todo["finished"]
            ctk.CTkLabel(row, text=todo["title"], anchor="w", justify="left", wraplength=380,
                         text_color=theme.MUTED if done else theme.TEXT,
                         font=theme.font(13, "bold" if not done else "normal", overstrike=done)).grid(
                row=0, column=1, sticky="ew", pady=(13, 0))

            meta = ctk.CTkFrame(row, fg_color="transparent")
            meta.grid(row=1, column=1, sticky="w", pady=(4, 13))
            color = theme.DANGER if status == rem.OVERDUE else (
                "#8A6A05" if status == rem.SOON else theme.SUB)
            rule_text = rpt.describe(todo)
            if rule_text:
                tag_fg, tag_bg = theme.ACCENT_TEXT, theme.ACCENT_SOFT
                if status == rem.OVERDUE:
                    tag_fg, tag_bg = "#8E2A1E", "#F1BFB2"
                elif status == rem.SOON:
                    tag_fg, tag_bg = "#6B5300", "#EFD97F"
                theme.tag(meta, rule_text, tag_fg, tag_bg).pack(side="left")
                ctk.CTkLabel(meta, text="  ", text_color=theme.LINE, height=16,
                             font=theme.font(11)).pack(side="left")
            ctk.CTkLabel(meta, text=f"截止 {rem.fmt_due(todo['due'], now)}", text_color=color,
                         height=16, font=theme.font(11)).pack(side="left")
            if not done:
                ctk.CTkLabel(meta, text=" · ", text_color=theme.LINE, height=16,
                             font=theme.font(11)).pack(side="left")
                ctk.CTkLabel(meta, text=rem.humanize_delta(todo["due"], now), text_color=color,
                             height=16, font=theme.font(11, "bold" if status in (rem.SOON, rem.OVERDUE)
                                                        else "normal")).pack(side="left")

        if hidden:
            ctk.CTkLabel(self.list_frame, text=f"另有 {hidden} 项待办，打开 TodoTime 查看",
                         text_color=theme.ON_DARK_DIM, font=theme.font(11), anchor="w").pack(
                fill="x", pady=(4, 0), padx=4)

    # ------------------------------------------------------------ 交互
    def _toggle(self, todo: dict) -> None:
        if todo["repeat"]:  # 周期任务：算这一次做完，滚到下一次并从弹窗里移除
            db.complete_or_roll(todo["id"])
            self.items.pop(todo["id"], None)
            self._render()
            self.on_change()
            if not self.items or all(t["finished"] for t in self.items.values()):
                self.after(600, self._close_quiet)
            return
        finished = not todo["finished"]
        db.set_finished(todo["id"], finished)
        todo["finished"] = finished
        self._render()
        self.on_change()
        if all(t["finished"] for t in self.items.values()):
            self.after(600, self._close_quiet)

    def _complete_all(self) -> None:
        for todo in list(self.items.values()):
            if todo["repeat"]:
                db.complete_or_roll(todo["id"])
                self.items.pop(todo["id"], None)
            else:
                db.set_finished(todo["id"], True)
                todo["finished"] = True
        self._render()
        self.on_change()
        self.after(400, self._close_quiet)

    def _open_app(self) -> None:
        self.on_open_app()
        self._close_quiet()

    def _snooze_all(self) -> None:
        pending = [t["id"] for t in self.items.values() if not t["finished"]]
        if pending:
            self.on_snooze(pending, 30)
        self._close_quiet()

    def _close_quiet(self) -> None:
        try:
            self.destroy()
        except Exception:
            pass

