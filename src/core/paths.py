"""路径与常量。"""
import os
import sys
from pathlib import Path

APP_NAME = "TodoTime"


def resource_path(rel: str) -> str:
    """打包后从 _MEIPASS 取资源，源码运行时从 src 目录取。"""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, rel)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", rel)


def data_dir() -> Path:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = Path(base) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


DATA_DIR = data_dir()
DB_PATH = str(DATA_DIR / "todotime.db")
ICON_PATH = resource_path(os.path.join("assets", "icon.ico"))
TRAY_ICON_PATH = resource_path(os.path.join("assets", "tray.png"))
