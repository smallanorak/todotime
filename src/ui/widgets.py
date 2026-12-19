"""自己实现的可点击控件。

CustomTkinter 的 CTkButton / CTkCheckBox 在滚动区域里会出现「看得见、点不动」的问题
（内部把点击绑在 canvas 上，真实鼠标按下后命令不触发），
所以卡片里的勾选框和文字按钮直接用原生 Tk 控件画，事件一定收得到。
"""
import tkinter as tk

from ui import theme


def _round_rect(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float,
                radius: float, **kwargs):
    points = [
        x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
        x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class CheckSquare(tk.Canvas):
    """方形勾选框：点一下切换状态，样式与界面其它地方保持一致。"""

    def __init__(self, master, checked: bool = False, command=None, size: int = 18,
                 box: int = 24, fg: str = theme.ACCENT, border: str = "#C5D8CA",
                 bg: str = "#FFFFFF", mark: str = "#FFFFFF"):
        super().__init__(master, width=box, height=box, highlightthickness=0, bd=0,
                         bg=bg, cursor="hand2")
        self.command = command
        self.checked = checked
        self.size = size
        self.fg = fg
        self.border = border
        self.bg = bg
        self.mark = mark
        self._draw()
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw(hover=False))

    def _draw(self, hover: bool = False) -> None:
        self.delete("all")
        pad = (int(self["width"]) - self.size) // 2
        x1, y1 = pad, pad
        x2, y2 = pad + self.size, pad + self.size
        if self.checked:
            _round_rect(self, x1, y1, x2, y2, 5, fill=self.fg, outline=self.fg)
            self.create_line(x1 + 4, y1 + 9, x1 + 8, y1 + 13, x1 + 14, y1 + 5,
                             fill=self.mark, width=2, capstyle="round", joinstyle="round")
        else:
            outline = theme.ACCENT if hover else self.border
            _round_rect(self, x1, y1, x2, y2, 5, fill=self.bg, outline=outline, width=2)

    def _on_click(self, _event=None) -> None:
        if callable(self.command):
            self.command()


def bg_of(widget, fallback: str = "#FFFFFF") -> str:
    """找一个控件实际显示出来的底色，自绘控件要跟父容器融在一起。"""
    cur = widget
    while cur is not None:
        for option in ("fg_color", "bg"):
            try:
                color = cur.cget(option)
            except Exception:
                continue
            if isinstance(color, (list, tuple)):
                color = color[-1]
            if color and str(color) not in ("transparent", "systemTransparent", ""):
                return str(color)
        cur = getattr(cur, "master", None)
    return fallback


class PillButton(tk.Canvas):
    """自己画的圆角按钮：底色、文字、hover 都在画布上重绘。

    这么做是因为 CustomTkinter 的按钮在弹窗和滚动列表里会出现点不动的情况，
    而原生画布控件的点击是最可靠的。
    """

    def __init__(self, master, text: str, command=None, width: int | None = None,
                 height: int = 28, bg: str = theme.ACCENT, fg: str = "#FFFFFF",
                 hover_bg: str | None = None, hover_fg: str | None = None,
                 size: int = 11, bold: bool = False, radius: int | None = None,
                 padx: int = 14, anchor: str = "center",
                 border: str | None = None, border_width: int = 0):
        self._base = bg_of(master)
        if width is None:
            width = int(theme.text_width(text, cjk=size, ascii_=size * 0.58)) + padx * 2
        super().__init__(master, width=width, height=height, bg=self._base,
                         highlightthickness=0, bd=0, cursor="hand2")
        self._command = command
        self._text = text
        self._bg = bg
        self._fg = fg
        self._hover_bg = hover_bg or bg
        self._hover_fg = hover_fg or fg
        self._size = size
        self._bold = bold
        self._radius = height // 2 if radius is None else radius
        self._anchor = anchor
        self._padx = padx
        self._border = border
        self._border_width = border_width
        self._hover = False
        self._draw()
        self.bind("<Button-1>", self._fire)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    # ---------------------------------------------------- 绘制
    def _draw(self) -> None:
        self.delete("all")
        w = int(self["width"])
        h = int(self["height"])
        fill = self._hover_bg if self._hover else self._bg
        text_color = self._hover_fg if self._hover else self._fg
        outline = self._border or fill
        _round_rect(self, 1, 1, w - 1, h - 1, self._radius, fill=fill, outline=outline,
                    width=self._border_width or 1)
        anchor = "w" if self._anchor == "w" else "center"
        x = 12 if anchor == "w" else w / 2
        self.create_text(x, h / 2, text=self._text, fill=text_color, anchor=anchor,
                         font=(theme.FONT_FAMILY, -self._size,
                               "bold" if self._bold else "normal"))

    def set_text(self, text: str) -> None:
        self._text = text
        self._draw()

    def resize(self, width: int) -> None:
        self.configure(width=width)
        self._draw()

    def set_style(self, bg: str | None = None, fg: str | None = None,
                  hover_bg: str | None = None, hover_fg: str | None = None,
                  bold: bool | None = None, border: str | None = None,
                  border_width: int | None = None) -> None:
        if bg is not None:
            self._bg = self._hover_bg = bg
        if fg is not None:
            self._fg = self._hover_fg = fg
        if hover_bg is not None:
            self._hover_bg = hover_bg
        if hover_fg is not None:
            self._hover_fg = hover_fg
        if bold is not None:
            self._bold = bold
        if border is not None:
            self._border = border
        if border_width is not None:
            self._border_width = border_width
        self._draw()

    # ---------------------------------------------------- 事件
    def _fire(self, _event=None) -> None:
        if callable(self._command):
            self._command()

    def _on_enter(self, _event=None) -> None:
        self._hover = True
        self._draw()

    def _on_leave(self, _event=None) -> None:
        self._hover = False
        self._draw()


class TextButton(tk.Label):
    """文字按钮：按下即触发，带 hover 变色。"""

    def __init__(self, master, text: str, command, fg: str = theme.SUB,
                 bg: str = "#FFFFFF", hover_fg: str | None = None,
                 hover_bg: str | None = None, size: int = 12, bold: bool = False,
                 padx: int = 6, pady: int = 2):
        super().__init__(
            master, text=text, fg=fg, bg=bg or master.cget("fg_color"), cursor="hand2",
            font=(theme.FONT_FAMILY, -size, "bold" if bold else "normal"),
            padx=padx, pady=pady, borderwidth=0, highlightthickness=0,
        )
        self.command = command
        self._fg, self._bg = fg, bg
        self._hover_fg = hover_fg or fg
        self._hover_bg = hover_bg or bg
        self.bind("<Button-1>", self._fire)
        self.bind("<Enter>", lambda e: self.configure(fg=self._hover_fg, bg=self._hover_bg))
        self.bind("<Leave>", lambda e: self.configure(fg=self._fg, bg=self._bg))

    def _fire(self, _event=None) -> None:
        if callable(self.command):
            self.command()
