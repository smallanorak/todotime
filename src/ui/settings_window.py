"""设置窗口。"""
import customtkinter as ctk
from tkinter import filedialog, messagebox

from core import autostart, db
from ui import theme
from ui.crazy_reminder import DEFAULT_BG, PRESET_BACKGROUNDS
from ui.dialogs import ModalDialog
from ui.toggle import ToggleSwitch
from ui.widgets import PillButton

ADVANCE_OPTIONS = {"到点才提醒": "0", "提前 10 分钟": "10", "提前 30 分钟": "30", "提前 1 小时": "60"}
POLL_OPTIONS = {"不自动检查": "0", "每 15 分钟": "15", "每 30 分钟": "30", "每 1 小时": "60"}


class SettingsWindow(ModalDialog):
    def __init__(self, master, on_saved):
        super().__init__(master, "设置", 470, 716)
        height = 716
        try:
            avail = int(self.winfo_screenheight() / self._get_window_scaling()) - 80
            height = max(420, min(716, avail))
            self._dlg_height = height
        except Exception:
            pass
        self.on_saved = on_saved

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=24, pady=(8, 18))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", width=430,
                                        height=max(260, height - 112))
        scroll.pack(fill="both", expand=True, padx=(12, 4), pady=(8, 0))
        body = ctk.CTkFrame(scroll, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=(6, 8))

        ctk.CTkLabel(body, text="设置", text_color=theme.ON_DARK, font=theme.font(17, "bold"),
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(body, text="提醒节奏都保存在本地，随时可以改。", text_color=theme.ON_DARK_SOFT,
                     font=theme.font(11), anchor="w").pack(fill="x", pady=(2, 16))

        card = ctk.CTkFrame(body, fg_color=theme.CARD, corner_radius=10, border_width=1,
                            border_color=theme.LINE)
        card.pack(fill="x")
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=16)

        # 开机自动检查
        row1 = ctk.CTkFrame(inner, fg_color="transparent")
        row1.pack(fill="x")
        ctk.CTkLabel(row1, text="开机后自动检查待办", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        self.switch_start = ToggleSwitch(row1, command=self._on_start_toggle)
        self.switch_start.pack(side="right")
        if db.get_bool("auto_start"):
            self.switch_start.select()
        ctk.CTkLabel(inner, text="登录 Windows 后自动在托盘启动并检查", text_color=theme.MUTED,
                     font=theme.font(11), anchor="w").pack(fill="x", pady=(2, 12))

        # 提前提醒
        row2 = ctk.CTkFrame(inner, fg_color="transparent")
        row2.pack(fill="x")
        ctk.CTkLabel(row2, text="提前提醒", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        self.advance_menu = ctk.CTkOptionMenu(
            row2, values=list(ADVANCE_OPTIONS.keys()), width=132, height=30, corner_radius=8,
            fg_color="#F2F8F3", button_color="#E5EFE8", button_hover_color="#DCEBDF",
            text_color=theme.TEXT, dropdown_fg_color=theme.CARD, dropdown_text_color=theme.TEXT,
            dropdown_hover_color=theme.ACCENT_SOFT, font=theme.font(12),
            dropdown_font=theme.font(12),
        )
        self.advance_menu.pack(side="right")
        self._select_by_value(self.advance_menu, ADVANCE_OPTIONS, db.get_config("advance_minutes", "30"))
        ctk.CTkLabel(inner, text="距离截止时间还有多久开始提醒", text_color=theme.MUTED,
                     font=theme.font(11), anchor="w").pack(fill="x", pady=(2, 12))

        # 轮询间隔
        row3 = ctk.CTkFrame(inner, fg_color="transparent")
        row3.pack(fill="x")
        ctk.CTkLabel(row3, text="后台检查间隔", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        self.poll_menu = ctk.CTkOptionMenu(
            row3, values=list(POLL_OPTIONS.keys()), width=132, height=30, corner_radius=8,
            fg_color="#F2F8F3", button_color="#E5EFE8", button_hover_color="#DCEBDF",
            text_color=theme.TEXT, dropdown_fg_color=theme.CARD, dropdown_text_color=theme.TEXT,
            dropdown_hover_color=theme.ACCENT_SOFT, font=theme.font(12),
            dropdown_font=theme.font(12),
        )
        self.poll_menu.pack(side="right")
        self._select_by_value(self.poll_menu, POLL_OPTIONS, db.get_config("poll_minutes", "30"))
        ctk.CTkLabel(inner, text="程序在后台时，多久检查一次待办", text_color=theme.MUTED,
                     font=theme.font(11), anchor="w").pack(fill="x", pady=(2, 12))

        # 提示音
        row4 = ctk.CTkFrame(inner, fg_color="transparent")
        row4.pack(fill="x")
        ctk.CTkLabel(row4, text="提醒时播放提示音", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        self.switch_sound = ToggleSwitch(row4)
        self.switch_sound.pack(side="right")
        if db.get_bool("sound"):
            self.switch_sound.select()

        # 关闭窗口时是否缩到托盘（默认关闭窗口即退出，避免"关不掉"）
        row4b = ctk.CTkFrame(inner, fg_color="transparent")
        row4b.pack(fill="x", pady=(12, 0))
        ctk.CTkLabel(row4b, text="关闭窗口后留在托盘", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        self.switch_close = ToggleSwitch(row4b)
        self.switch_close.pack(side="right")
        if db.get_config("close_to_tray", "0") == "1":
            self.switch_close.select()
        ctk.CTkLabel(inner, text="关掉时点 × 直接退出；打开时点 × 只是收到托盘，右键托盘图标可退出",
                     text_color=theme.MUTED, font=theme.font(11), anchor="w").pack(fill="x", pady=(2, 12))

        # 提醒形式：只定义两种模式长什么样，具体用哪种由每条待办自己决定
        head_row = ctk.CTkFrame(inner, fg_color="transparent")
        head_row.pack(fill="x", pady=(14, 8))
        ctk.CTkLabel(head_row, text="提醒形式", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13, "bold")).pack(side="left")
        ctk.CTkLabel(head_row, text="只定两种模式的样子，用哪种由每条待办自己选", text_color=theme.MUTED,
                     anchor="w", font=theme.font(11)).pack(side="left", padx=(8, 0))

        row5 = ctk.CTkFrame(inner, fg_color="transparent")
        row5.pack(fill="x")
        ctk.CTkLabel(row5, text="常规提醒", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        ctk.CTkLabel(row5, text="浮窗 · 逐条勾选 · 稍后 30 分钟", text_color=theme.MUTED,
                     anchor="e", font=theme.font(11)).pack(side="right")

        row6 = ctk.CTkFrame(inner, fg_color="transparent")
        row6.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row6, text="疯狂提醒", text_color=theme.TEXT, anchor="w",
                     font=theme.font(13)).pack(side="left")
        tools = ctk.CTkFrame(row6, fg_color="transparent")
        tools.pack(side="right")
        stored = db.get_config("crazy_bg", "") or ""
        if stored and stored not in PRESET_BACKGROUNDS.values() and not stored.startswith("image:"):
            stored = DEFAULT_BG  # 旧版本存的颜色，回落到当前默认
        self._bg_value = stored
        self._bg_buttons: dict[str, ctk.CTkButton] = {}
        for name, color in PRESET_BACKGROUNDS.items():
            swatch = PillButton(tools, "", command=lambda c=color: self._set_bg(c),
                                width=22, height=22, radius=11, bg=color, hover_bg=color,
                                border=theme.LINE, border_width=1)
            swatch.pack(side="left", padx=(6, 0))
            self._bg_buttons[color] = swatch
        PillButton(tools, "图片…", command=self._pick_bg_image, width=56, height=26, radius=7,
                   size=11, bg="#ECF3EE", fg=theme.TEXT, hover_bg="#E0EBE3").pack(side="left", padx=(8, 0))
        PillButton(tools, "纯色", command=self._clear_bg_image, width=48, height=26, radius=7,
                   size=11, bg="#FFFFFF", fg=theme.SUB, hover_bg="#F1F7F2").pack(side="left", padx=(4, 0))
        self._style_bg()
        ctk.CTkLabel(inner, text="全屏铺满 · 可选底色或用自己的图片 · 必须处理才会关闭",
                     text_color=theme.MUTED, font=theme.font(11), anchor="w").pack(
            fill="x", pady=(2, 12))

        # 数据管理
        ctk.CTkLabel(body, text="数据", text_color=theme.ON_DARK, font=theme.font(12, "bold"),
                     anchor="w").pack(fill="x", pady=(18, 8))
        data_card = ctk.CTkFrame(body, fg_color=theme.CARD, corner_radius=10, border_width=1,
                                 border_color=theme.LINE)
        data_card.pack(fill="x")
        data_inner = ctk.CTkFrame(data_card, fg_color="transparent")
        data_inner.pack(fill="x", padx=18, pady=14)
        PillButton(data_inner, "导出备份", command=self._export, width=88, height=32, radius=8, size=13, bg="#ECF3EE", fg=theme.TEXT, hover_bg="#E0EBE3").pack(side="left")
        PillButton(data_inner, "导入备份", command=self._import, width=88, height=32, radius=8, size=13, bg="#ECF3EE", fg=theme.TEXT, hover_bg="#E0EBE3").pack(side="left", padx=(8, 0))
        PillButton(data_inner, "清空全部待办", command=self._clear, width=104, height=32, radius=8, size=12, bg="#FCE6E2", fg=theme.DANGER, hover_bg="#F7D3CD").pack(side="left", padx=(8, 0))
        ctk.CTkLabel(data_inner, text="数据只保存在本机", text_color=theme.MUTED,
                     font=theme.font(11)).pack(side="right")

        PillButton(footer, "保存", command=self._save, width=88, height=36, radius=8, size=13, bg=theme.ACCENT, fg="#FFFFFF", hover_bg=theme.ACCENT_HOVER, bold=True).pack(side="right")
        PillButton(footer, "取消", command=self.on_cancel, width=76, height=36, radius=8, size=13, bg="#ECF3EE", fg=theme.TEXT, hover_bg="#E0EBE3").pack(side="right", padx=(0, 10))

        self.show()

    # ------------------------------------------------------------ 内部
    @staticmethod
    def _select_by_value(menu: ctk.CTkOptionMenu, mapping: dict, value: str) -> None:
        for label, v in mapping.items():
            if v == str(value):
                menu.set(label)
                return
        menu.set(list(mapping.keys())[0])

    def _on_start_toggle(self) -> None:
        pass

    # ---- 疯狂提醒的形式：背景 ----
    def _set_bg(self, color: str) -> None:
        self._bg_value = color
        self._style_bg()

    def _clear_bg_image(self) -> None:
        self._bg_value = DEFAULT_BG
        self._style_bg()

    def _pick_bg_image(self) -> None:
        path = filedialog.askopenfilename(
            title="选一张疯狂模式的背景图",
            filetypes=[("图片", "*.jpg *.jpeg *.png *.bmp *.webp")],
        )
        if not path:
            return
        self._bg_value = "image:" + path.replace("\\", "/")
        self._style_bg()

    def _style_bg(self) -> None:
        active = self._bg_value if self._bg_value in self._bg_buttons else None
        for color, swatch in self._bg_buttons.items():
            if color == active:
                swatch.set_style(border="#FFFFFF", border_width=2)
                swatch.set_text("✓")
            else:
                swatch.set_style(border=theme.LINE, border_width=1)
                swatch.set_text("")

    def _export(self) -> None:
        path = filedialog.asksaveasfilename(
            title="导出待办备份", defaultextension=".json",
            initialfile="todotime-backup.json", filetypes=[("JSON 文件", "*.json")],
        )
        if not path:
            return
        try:
            db.backup_json(path)
            messagebox.showinfo("导出完成", f"已导出到：\n{path}")
        except Exception as exc:
            messagebox.showerror("导出失败", str(exc))

    def _import(self) -> None:
        path = filedialog.askopenfilename(
            title="选择待办备份", filetypes=[("JSON 文件", "*.json")],
        )
        if not path:
            return
        if not messagebox.askyesno(
                "导入待办备份",
                "导入会用备份内容替换当前全部待办。\n导入前会自动备份当前数据，确定继续？"):
            return
        try:
            count, backup_path = db.import_json(path)
            self.on_saved()
            tip = f"已导入 {count} 条待办"
            if backup_path:
                tip += f"\n原数据已备份到：\n{backup_path}"
            messagebox.showinfo("导入完成", tip)
        except Exception as exc:
            messagebox.showerror("导入失败", str(exc))

    def _clear(self) -> None:
        if not messagebox.askyesno(
                "清空全部待办", "这会删除所有待办（清空前会自动保存一份备份）。确定继续？"):
            return
        backup_path = db.clear_all()
        self.on_saved()
        if backup_path:
            messagebox.showinfo("已清空", f"清空前的数据已备份到：\n{backup_path}")

    def _save(self) -> None:
        auto_start = bool(self.switch_start.get())
        db.set_bool("auto_start", auto_start)
        db.set_config("advance_minutes", ADVANCE_OPTIONS[self.advance_menu.get()])
        db.set_config("poll_minutes", POLL_OPTIONS[self.poll_menu.get()])
        db.set_bool("sound", bool(self.switch_sound.get()))
        db.set_bool("close_to_tray", bool(self.switch_close.get()))
        db.set_config("crazy_bg", self._bg_value or DEFAULT_BG)
        autostart.sync(auto_start)
        self.on_saved()
        self.on_cancel()





