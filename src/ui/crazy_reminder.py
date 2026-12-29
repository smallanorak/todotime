"""疯狂模式提醒：全屏大窗，背景可以是纯色，也可以是自定义图片。"""
import os
from datetime import datetime

import customtkinter as ctk
from PIL import Image

from core import db
from core import repeat as rpt
from core import reminder as rem
from core.paths import ICON_PATH
from ui import theme
from ui.widgets import CheckSquare, PillButton

MAX_ROWS = 5

# 预设背景色（都是深色，保证白字可读）
PRESET_BACKGROUNDS = {
    "森林": "#1E4A28",
    "墨黑": "#15191D",
    "暗红": "#7A2020",
    "深棕": "#4A3220",
    "紫黑": "#3B2258",
}
DEFAULT_BG = PRESET_BACKGROUNDS["森林"]


def resolve_background(value: str):
    """返回 (纯色, 图片路径)。"""
    value = (value or "").strip()
    if value.startswith("image:"):
        path = value[6:]
        if os.path.exists(path):
            return DEFAULT_BG, path
        return DEFAULT_BG, None
    if value.startswith("#") and len(value) == 7:
        if value.upper() in {c.upper() for c in PRESET_BACKGROUNDS.values()}:
            return value, None
        return DEFAULT_BG, None  # 旧版本存的颜色已经不在预设里，回落到默认
    return DEFAULT_BG, None


class CrazyReminder(ctk.CTkToplevel):
    """铺满屏幕的大窗提醒：不点按钮不会自己消失。"""

    def __init__(self, master, items: list[dict], advance_minutes: int,
                 on_change, on_open_app, on_snooze, bg_value: str = ""):
        super().__init__(master)
        self._deactivate_windows_window_header_manipulation = True
        self.withdraw()
        self.items = {t["id"]: t for t in items}
        self.advance_minutes = advance_minutes
        self.on_change = on_change
        self.on_open_app = on_open_app
        self.on_snooze = on_snooze
        self.bg_color, self.bg_image_path = resolve_background(bg_value)

        self.title("TodoTime · 到点了")
        self.configure(fg_color=self.bg_color)
        self.overrideredirect(False)
        try:
            self.iconbitmap(ICON_PATH)
        except Exception:
            pass

        self._bg_label = None
        self._build_background()
        self._build_content()

        self.bind("<Escape>", lambda e: self._snooze_all())
        self.protocol("WM_DELETE_WINDOW", self._snooze_all)
        self._render()
        self.after(50, self._go_fullscreen)

    # ------------------------------------------------------------ 背景
    def _build_background(self) -> None:
        if not self.bg_image_path:
            return
        try:
            width = self.winfo_screenwidth()
            height = self.winfo_screenheight()
            image = Image.open(self.bg_image_path).convert("RGB")
            image = self._cover(image, width, height)
            self._bg_photo = ctk.CTkImage(light_image=image, size=(width, height))
            self._bg_label = ctk.CTkLabel(self, text="", image=self._bg_photo)
            self._bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        except Exception:
            self._bg_label = None

    @staticmethod
    def _cover(image: Image.Image, width: int, height: int) -> Image.Image:
        """等比裁剪铺满屏幕。"""
        ratio = max(width / image.width, height / image.height)
        size = (max(1, int(image.width * ratio)), max(1, int(image.height * ratio)))
        image = image.resize(size, Image.LANCZOS)
        left = (image.width - width) // 2
        top = (image.height - height) // 2
        return image.crop((left, top, left + width, top + height))

    # ------------------------------------------------------------ 布局
    def _build_content(self) -> None:
        if self.bg_image_path:
            self.content = ctk.CTkFrame(self, fg_color="#16281A", corner_radius=20,
                                        border_width=1, border_color="#2A4530")
            self.content.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.72, relheight=0.84)
        else:
            self.content = ctk.CTkFrame(self, fg_color=self.bg_color, corner_radius=0)
            self.content.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.72, relheight=0.86)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(26, 0), padx=30)
        self.headline = ctk.CTkLabel(header, text="", text_color="#FFFFFF",
                                     font=theme.font(40, "bold"), anchor="w", height=56)
        self.headline.pack(fill="x")
        self.subtitle = ctk.CTkLabel(header, text="", text_color="#DDEBE1", anchor="w",
                                     font=theme.font(16), height=26)
        self.subtitle.pack(fill="x", pady=(8, 0))

        self.list_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.list_frame.grid(row=2, column=0, sticky="nsew", pady=(22, 0))
        self.list_frame.grid_columnconfigure(0, weight=1)
        self.list_frame.grid_rowconfigure(0, weight=1)
        self.list_frame.grid_rowconfigure(2, weight=1)
        self.rows_box = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        self.rows_box.grid(row=1, column=0, sticky="ew")
        self.rows_box.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(self.content, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", pady=(18, 10), padx=30)
        PillButton(footer, "稍后提醒（30 分钟）", command=self._snooze_all, width=200, height=48,
                   radius=10, size=14, bg="#ECF3EE", fg=theme.TEXT,
                   hover_bg="#E0EBE3").pack(side="left")
        PillButton(footer, "打开 TodoTime", command=self._open_app, width=200, height=48,
                   radius=10, size=15, bg="#5E9B68", fg="#FFFFFF", hover_bg="#4E8A59",
                   bold=True).pack(side="right")
        PillButton(footer, "全部标为完成", command=self._complete_all, width=200, height=48,
                   radius=10, size=14, bg="#ECF3EE", fg=theme.TEXT,
                   hover_bg="#E0EBE3").pack(side="right", padx=(0, 14))

        ctk.CTkLabel(self.content, text="按 Esc 也会稍后提醒 · 处理完才会自动关闭",
                     text_color="#A9BFAF", font=theme.font(12)).grid(row=4, column=0, pady=(2, 16))

    def _go_fullscreen(self) -> None:
        try:
            self.attributes("-fullscreen", True)
        except Exception:
            pass
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.focus_force()
        if self._bg_label is not None:
            self._bg_label.lower()

    # ------------------------------------------------------------ 渲染
    def add_items(self, items: list[dict]) -> None:
        """全屏提醒已打开时合并新到期任务。"""
        for todo in items:
            self.items[todo["id"]] = todo
        self._render()
        try:
            self.lift()
            self.attributes("-topmost", True)
        except Exception:
            pass

    def _render(self) -> None:
        for child in self.rows_box.winfo_children():
            child.destroy()

        now = datetime.now()
        active = [t for t in self.items.values() if not t["finished"]]
        if active:
            self.headline.configure(text=f"该动手了，{len(active)} 件事到点了")
            self.subtitle.configure(text="勾掉已经做完的；实在做不了，就点稍后提醒。")
        else:
            self.headline.configure(text="全部处理完了")
            self.subtitle.configure(text="可以喘口气了。")

        ordered = sorted(self.items.values(), key=lambda t: t["due"])
        for todo in ordered[:MAX_ROWS]:
            status = rem.status_of(todo, now, self.advance_minutes)
            row_bg, row_border = theme.CARD, theme.LINE
            if status == rem.OVERDUE:
                row_bg, row_border = theme.ROW_OVERDUE, theme.ROW_OVERDUE_BORDER
            elif status == rem.SOON:
                row_bg, row_border = theme.ROW_SOON, theme.ROW_SOON_BORDER

            row = ctk.CTkFrame(self.rows_box, fg_color=row_bg, corner_radius=12,
                               border_width=1, border_color=row_border)
            row.pack(fill="x", pady=7, padx=22)
            row.grid_columnconfigure(1, weight=1)

            check = CheckSquare(
                row, checked=todo["finished"], command=lambda t=todo: self._toggle(t),
                size=26, box=34, border=theme.ACCENT, bg=row_bg,
            )
            check.grid(row=0, column=0, rowspan=2, padx=(20, 14), pady=(18, 0), sticky="n")

            done = todo["finished"]
            ctk.CTkLabel(row, text=todo["title"], anchor="w", justify="left", wraplength=900,
                         text_color=theme.MUTED if done else theme.TEXT,
                         font=theme.font(20, "bold" if not done else "normal", overstrike=done)).grid(
                row=0, column=1, sticky="ew", pady=(16, 0), padx=(0, 16))

            if not done:
                color = theme.DANGER if status == rem.OVERDUE else (
                    "#8A6A05" if status == rem.SOON else theme.SUB)
                rule_text = rpt.describe(todo)
                meta_text = f"截止 {rem.fmt_due(todo['due'], now)} · {rem.humanize_delta(todo['due'], now)}"
                if rule_text:
                    meta_text = f"{rule_text} · {meta_text}"
                ctk.CTkLabel(row, text=meta_text,
                             text_color=color, anchor="w",
                             font=theme.font(14, "bold" if status in (rem.SOON, rem.OVERDUE) else "normal")
                             ).grid(row=1, column=1, sticky="w", pady=(6, 16), padx=(0, 16))

        hidden = max(len(ordered) - MAX_ROWS, 0)
        if hidden:
            ctk.CTkLabel(self.rows_box, text=f"另有 {hidden} 项，打开 TodoTime 查看",
                         text_color="#A9BFAF", font=theme.font(13)).pack(pady=(10, 0))

    # ------------------------------------------------------------ 交互
    def _toggle(self, todo: dict) -> None:
        if todo["repeat"]:  # 周期任务：算这一次做完，滚到下一次
            db.complete_or_roll(todo["id"])
            self.items.pop(todo["id"], None)
            self._render()
            self.on_change()
            if not self.items or all(t["finished"] for t in self.items.values()):
                self.after(700, self._close_quiet)
            return
        finished = not todo["finished"]
        db.set_finished(todo["id"], finished)
        todo["finished"] = finished
        self._render()
        self.on_change()
        if all(t["finished"] for t in self.items.values()):
            self.after(700, self._close_quiet)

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
        self.after(500, self._close_quiet)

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
            self.attributes("-fullscreen", False)
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass

