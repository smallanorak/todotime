"""TodoTime 入口。"""
import os
import sys

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from core.logs import log_exception  # noqa: E402
from core.singleton import InstanceGuard  # noqa: E402


def main() -> int:
    sys.excepthook = log_exception

    guard = InstanceGuard()
    if guard.already_running:
        guard.signal_running_instance()
        return 0

    from ui.main_window import App

    silent = "--silent" in sys.argv
    app = App(silent=silent)
    guard.listen_show_requests(lambda: app._queue.put(app.show_window))
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
