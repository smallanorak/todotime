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

from PIL import Image, ImageGrab  # noqa: E402

from core import autostart, db  # noqa: E402

autostart.sync = lambda *_a, **_k: None  # 截图不碰开机启动项

from ui.dialogs import EditorDialog  # noqa: E402
from ui.main_window import App  # noqa: E402
from ui.reminder_window import ReminderWindow  # noqa: E402
from ui.settings_window import SettingsWindow  # noqa: E402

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


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.wintypes.DWORD), ("biWidth", ctypes.wintypes.LONG),
        ("biHeight", ctypes.wintypes.LONG), ("biPlanes", ctypes.wintypes.WORD),
        ("biBitCount", ctypes.wintypes.WORD), ("biCompression", ctypes.wintypes.DWORD),
        ("biSizeImage", ctypes.wintypes.DWORD), ("biXPelsPerMeter", ctypes.wintypes.LONG),
        ("biYPelsPerMeter", ctypes.wintypes.LONG), ("biClrUsed", ctypes.wintypes.DWORD),
        ("biClrImportant", ctypes.wintypes.DWORD),
    ]


def print_window(hwnd) -> Image.Image:
    """直接让窗口把内容画到内存里：不受遮挡、不会把阴影和桌面带进来。"""
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    rect = ctypes.wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetWindowDC(hwnd)
    memdc = gdi32.CreateCompatibleDC(hdc)
    bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
    gdi32.SelectObject(memdc, bitmap)
    user32.PrintWindow(hwnd, memdc, 2)  # PW_RENDERFULLCONTENT
    header = _BITMAPINFOHEADER()
    header.biSize = ctypes.sizeof(header)
    header.biWidth = width
    header.biHeight = -height  # 负数＝从上到下，免得图上下颠倒
    header.biPlanes = 1
    header.biBitCount = 32
    header.biCompression = 0
    buffer = ctypes.create_string_buffer(width * height * 4)
    gdi32.GetDIBits(memdc, bitmap, 0, height, buffer, ctypes.byref(header), 0)
    image = Image.frombuffer("RGBA", (width, height), buffer, "raw", "BGRA", 0, 1)
    image = image.convert("RGB")
    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memdc)
    user32.ReleaseDC(hwnd, hdc)
    return image


def grab(win, name: str) -> None:
    win.update_idletasks()
    win.deiconify()
    win.lift()
    win.focus_force()
    pump(win, 0.8)
    hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
    image = print_window(hwnd)
    if image.width < 300:  # 窗口还没摆好位置，等一下重画
        pump(win, 1.0)
        image = print_window(hwnd)
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    frame = frame_bounds(hwnd)
    # GetWindowRect 带一圈 DWM 阴影，按可见边框裁掉
    box = (max(frame.left - rect.left, 0), max(frame.top - rect.top, 0),
           min(frame.right - rect.left, image.width), min(frame.bottom - rect.top, image.height))
    if box[2] - box[0] > 100 and box[3] - box[1] > 100:
        image = image.crop(box)
    # PrintWindow 对个别窗口会全黑，退回屏幕截图
    if image.getextrema()[0][1] < 8:
        box = (frame.left + 1, frame.top + 1, frame.right - 1, frame.bottom - 1)
        image = ImageGrab.grab(bbox=box, all_screens=True)
    path = DOCS / name
    image.save(path)
    print("SHOT", name, path.stat().st_size)


def seed() -> None:
    now = datetime.now()
    db.clear_all()
    db.add_todo("把季度报表发给财务", "财务那边等这份数据", now - timedelta(minutes=25))
    db.add_todo("吃药", "到点必须停下来", now + timedelta(minutes=9), mode="crazy")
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

    dlg = EditorDialog(app, lambda *_: None)
    pump(dlg, 0.9)
    grab(dlg, "preview-editor.png")
    dlg.on_cancel()
    pump(app, 0.3)

    settings = SettingsWindow(app, lambda: None)
    pump(settings, 1.0)
    grab(settings, "preview-settings.png")
    settings.on_cancel()
    pump(app, 0.3)

    items = [t for t in db.list_todos()
             if not t["finished"] and t["mode"] != "crazy"][:4]
    win = ReminderWindow(app, items, 30, lambda *_: None, lambda: None, lambda *_: None)
    pump(app, 1.4)
    grab(win, "preview-reminder-multi.png")

    win.destroy()
    app.destroy()
    print("DONE")
    os._exit(0)


if __name__ == "__main__":
    main()
