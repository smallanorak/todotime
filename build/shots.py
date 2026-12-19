"""重新生成 docs/ 下的界面截图。

- 用临时 APPDATA（%TEMP%\\todotime-shots-*），不碰真实待办数据
- 不写注册表（把 autostart.sync 换成空操作）
- 窗口会短暂显示并置顶，截图完成后自动退出

用法：
    .venv315\\Scripts\\python.exe build\\shots.py
"""
import ctypes
import ctypes.wintypes
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

# 必须在 import core 之前改 APPDATA：core.paths 在导入时就算好 DATA_DIR
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="todotime-shots-")

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

from PIL import ImageGrab  # noqa: E402

from core import autostart, db  # noqa: E402

autostart.sync = lambda *_a, **_k: None  # 截图不碰开机启动项

from ui.main_window import App  # noqa: E402
from ui.reminder_window import ReminderWindow  # noqa: E402

DOCS = ROOT / "docs"


def pump(win, seconds: float = 0.6) -> None:
    end = time.time() + seconds
    while time.time() < end:
        win.update()
        time.sleep(0.03)


def frame_bounds(hwnd):
    """可见边框（不含 DWM 阴影），比 GetWindowRect 更贴合窗口。"""
    rect = ctypes.wintypes.RECT()
    try:
        hr = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            ctypes.wintypes.HWND(hwnd), 9,  # DWMWA_EXTENDED_FRAME_BOUNDS
            ctypes.byref(rect), ctypes.sizeof(rect))
        if hr == 0:
            return rect
    except Exception:
        pass
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect


def grab(win, name: str) -> None:
    win.update_idletasks()
    win.lift()
    win.attributes("-topmost", True)
    pump(win, 0.8)
    hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
    rect = frame_bounds(hwnd)
    box = (rect.left + 1, rect.top + 1, rect.right - 1, rect.bottom - 1)
    path = DOCS / name
    ImageGrab.grab(bbox=box, all_screens=True).save(path)
    win.attributes("-topmost", False)
    print("SHOT", name, path.stat().st_size)


def seed() -> None:
    now = datetime.now()
    db.clear_all()
    db.add_todo("把季度报表发给财务", "财务那边等这份数据", now - timedelta(minutes=25))
    db.add_todo("回复客户邮件", "", now + timedelta(minutes=9))
    db.add_todo("预约明天的牙医", "", now + timedelta(minutes=24))
    db.add_todo("整理本周进度", "", now + timedelta(days=6), repeat_rule="weekly",
                clock="18:00", weekday=4)
    db.add_todo("提交报销单", "记得附上发票扫描件", now + timedelta(hours=3))
    done = db.add_todo("回复供应商报价", "", now + timedelta(hours=5))
    db.set_finished(done, True)


def main() -> None:
    db.init()
    seed()

    app = App()
    app.geometry("820x720")  # 加高一点，6 条待办一屏放下，避免出现滚动条
    pump(app, 1.2)
    grab(app, "preview-main.png")

    app.set_filter("全部")
    pump(app, 0.4)

    items = [t for t in db.list_todos() if not t["finished"]][:4]
    win = ReminderWindow(app, items, 30, lambda *_: None, lambda: None, lambda *_: None)
    pump(app, 1.4)
    grab(win, "preview-reminder-multi.png")

    win.destroy()
    app.destroy()
    print("DONE")
    os._exit(0)


if __name__ == "__main__":
    main()
