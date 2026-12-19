"""系统托盘图标与菜单。"""
import threading

import pystray
from PIL import Image

from core.paths import TRAY_ICON_PATH


class Tray:
    def __init__(self, on_open, on_check, on_settings, on_quit):
        image = Image.open(TRAY_ICON_PATH)
        menu = pystray.Menu(
            pystray.MenuItem("打开 TodoTime", lambda *_: on_open(), default=True),
            pystray.MenuItem("立即检查待办", lambda *_: on_check()),
            pystray.MenuItem("设置", lambda *_: on_settings()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", lambda *_: on_quit()),
        )
        self.icon = pystray.Icon("TodoTime", image, "TodoTime · 待办提醒", menu)

    def start(self) -> None:
        threading.Thread(target=self.icon.run, daemon=True).start()

    def stop(self) -> None:
        try:
            self.icon.stop()
        except Exception:
            pass
