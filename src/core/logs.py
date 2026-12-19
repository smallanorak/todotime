"""出错时把堆栈写进 %APPDATA%\\TodoTime\\error.log，方便回看现场。"""
import traceback

from core.paths import DATA_DIR


def log_text(text: str) -> None:
    try:
        with open(DATA_DIR / "error.log", "a", encoding="utf-8") as f:
            f.write(text.rstrip() + "\n\n")
    except Exception:
        pass


def log_exc(prefix: str = "") -> None:
    body = traceback.format_exc()
    log_text(f"[{prefix}]\n{body}" if prefix else body)


def log_exception(exc_type, exc_value, exc_tb) -> None:
    log_text("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
