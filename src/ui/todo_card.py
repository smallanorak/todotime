"""单条待办卡片。"""
from datetime import datetime

import customtkinter as ctk

from core import repeat
from core import reminder as rem
from ui import theme
from ui.widgets import CheckSquare, TextButton


class TodoCard(ctk.CTkFrame):
    def __init__(self, master, todo: dict, status: str, now: datetime,
                 on_toggle, on_edit, on_delete):
        row_bg, row_border = theme.CARD, theme.LINE
        check_border = "#C5D8CA"
        if status == rem.OVERDUE:
            row_bg, row_border, check_border = theme.ROW_OVERDUE, theme.ROW_OVERDUE_BORDER, "#E0A79C"
        elif status == rem.SOON:
            row_bg, row_border, check_border = theme.ROW_SOON, theme.ROW_SOON_BORDER, "#DFC96A"
        super().__init__(master, fg_color=row_bg, corner_radius=10,
                         border_width=1, border_color=row_border)
        self.todo = todo
        self._base_border = row_border
        self.grid_columnconfigure(1, weight=1)

        self.check = CheckSquare(
            self, checked=todo["finished"], command=lambda: on_toggle(todo),
            size=18, box=26, border=check_border, bg=row_bg,
        )
        self.check.grid(row=0, column=0, rowspan=2, padx=(13, 10), pady=(13, 0), sticky="n")

        # 文字块
        text_block = ctk.CTkFrame(self, fg_color="transparent")
        text_block.grid(row=0, column=1, rowspan=2, sticky="ew", pady=(12, 12))
        text_block.grid_columnconfigure(0, weight=1)

        title_color = theme.MUTED if status == rem.DONE else theme.TEXT
        self.title_label = ctk.CTkLabel(
            text_block, text=todo["title"], text_color=title_color, anchor="w",
            justify="left", wraplength=470, height=20,
            font=theme.font(14, "bold" if status != rem.DONE else "normal",
                            overstrike=(status == rem.DONE)),
        )
        self.title_label.grid(row=0, column=0, sticky="ew")

        meta = ctk.CTkFrame(text_block, fg_color="transparent", height=20)
        meta.grid(row=1, column=0, sticky="w", pady=(4, 0))

        due_color = theme.SUB
        if status == rem.OVERDUE:
            due_color = theme.DANGER
        elif status == rem.SOON:
            due_color = "#8A6A05"
        elif status == rem.DONE:
            due_color = theme.MUTED

        rule_text = repeat.describe(todo)
        if rule_text:  # 周期任务先给一个规则胶囊，一眼看出是每天还是每周
            tag_fg, tag_bg = theme.ACCENT_TEXT, theme.ACCENT_SOFT
            if status == rem.OVERDUE:
                tag_fg, tag_bg = "#8E2A1E", "#F1BFB2"
            elif status == rem.SOON:
                tag_fg, tag_bg = "#6B5300", "#EFD97F"
            elif status == rem.DONE:
                tag_fg, tag_bg = theme.MUTED, "#EFF5F0"
            theme.tag(meta, rule_text, tag_fg, tag_bg).pack(side="left", pady=(0, 0))
            ctk.CTkLabel(meta, text="  ", text_color=theme.LINE, height=18,
                         font=theme.font(12)).pack(side="left")

        ctk.CTkLabel(meta, text=rem.fmt_due(todo["due"], now), text_color=due_color, height=18,
                     font=theme.font(12)).pack(side="left")
        ctk.CTkLabel(meta, text=" · ", text_color=theme.LINE, height=18,
                     font=theme.font(12)).pack(side="left")
        if status == rem.DONE:
            delta_text = "已完成"
        else:
            delta_text = rem.humanize_delta(todo["due"], now)
        if status == rem.SOON:  # 整行已是黄底，文字加深加粗即可
            ctk.CTkLabel(meta, text=delta_text, text_color="#8A6A05", height=18,
                         font=theme.font(12, "bold")).pack(side="left")
        elif status == rem.OVERDUE:
            ctk.CTkLabel(meta, text=delta_text, text_color=theme.DANGER, height=18,
                         font=theme.font(12, "bold")).pack(side="left")
        else:
            ctk.CTkLabel(meta, text=delta_text, text_color=due_color, height=18,
                         font=theme.font(12)).pack(side="left")

        # 全屏提醒的任务带个很小的标记，不用翻编辑弹窗也知道它到点会铺满屏幕
        if todo.get("mode") == "crazy" and status != rem.DONE:
            theme.tag(meta, "全屏", "#7A5512", "#F6E9C4", font_size=10, height=17).pack(
                side="left", padx=(8, 0))

        if todo["remark"] and status != rem.DONE:
            remark_color = {"overdue": "#8C5A50", "soon": "#7F6A28"}.get(status, theme.MUTED)
            ctk.CTkLabel(text_block, text=todo["remark"], text_color=remark_color, anchor="w",
                         justify="left", wraplength=470, height=18, font=theme.font(11)).grid(
                row=2, column=0, sticky="ew", pady=(4, 0))

        # 操作区：原生 Tk 文字按钮，滚动区域里也一定点得动
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=0, column=2, rowspan=2, padx=(8, 10), pady=0, sticky="e")
        action_fg = "#7C6A64" if status == rem.OVERDUE else (
            "#7A6828" if status == rem.SOON else theme.SUB)
        hover_bg = "#F1BFB2" if status == rem.OVERDUE else (
            "#EFD97F" if status == rem.SOON else "#ECF3EE")
        TextButton(actions, "编辑", lambda: on_edit(todo), fg=action_fg, bg=row_bg,
                   hover_fg=theme.ACCENT, hover_bg=hover_bg, size=12).pack(side="left")
        TextButton(actions, "删除", lambda: on_delete(todo), fg=action_fg, bg=row_bg,
                   hover_fg=theme.DANGER, hover_bg=hover_bg, size=12).pack(side="left", padx=(12, 0))
