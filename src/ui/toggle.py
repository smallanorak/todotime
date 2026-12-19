"""自绘开关：customtkinter 6.0 的 CTkSwitch 在 Tk 9.0 下绘制异常，改用 Canvas 实现。"""
import tkinter as tk

import customtkinter as ctk

from ui import theme


def _scale(widget) -> float:
    try:
        return float(ctk.ScalingTracker.get_window_scaling(widget))
    except Exception:
        return 1.0


class ToggleSwitch(tk.Canvas):
    """简洁胶囊开关：开=主题蓝，关=浅灰；点击切换。"""

    def __init__(self, master, value: bool = False, command=None, bg: str = theme.CARD,
                 width: int = 44, height: int = 24, **kwargs):
        factor = _scale(master)
        self.w = int(round(width * factor))
        self.h = int(round(height * factor))
        super().__init__(master, width=self.w, height=self.h, bg=bg,
                         highlightthickness=0, bd=0, takefocus=0, **kwargs)
        self._value = bool(value)
        self._command = command
        self._bg = bg
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", lambda _e: self.configure(cursor="hand2"))
        self._render()

    # ---- 与 CTkSwitch 对齐的接口 ----
    def get(self) -> bool:
        return self._value

    def select(self) -> None:
        self._value = True
        self._render()

    def toggle(self) -> None:
        self._value = not self._value
        self._render()
        if self._command:
            self._command()

    def _on_click(self, _event=None) -> None:
        self.toggle()

    def _render(self) -> None:
        self.delete("all")
        w, h = self.w, self.h
        pad = max(2, int(round(h * 0.14)))
        track = theme.ACCENT if self._value else "#C9DFCD"
        self.create_oval(pad, pad, h - pad, h - pad, fill=track, outline=track)
        self.create_oval(w - h + pad, pad, w - pad, h - pad, fill=track, outline=track)
        self.create_rectangle(h / 2, pad, w - h / 2, h - pad, fill=track, outline=track)
        knob_pad = pad + max(1, int(round(h * 0.10)))
        knob_d = h - 2 * knob_pad
        if self._value:
            x0 = w - knob_pad - knob_d
        else:
            x0 = knob_pad
        self.create_oval(x0, knob_pad, x0 + knob_d, knob_pad + knob_d,
                         fill="#FFFFFF", outline="#FFFFFF")
