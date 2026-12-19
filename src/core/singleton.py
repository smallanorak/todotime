"""单实例互斥 + 第二次启动时唤醒已有窗口。"""
import ctypes
import threading

ERROR_ALREADY_EXISTS = 183
MUTEX_NAME = "Local\\TodoTime.SingleInstance"
EVENT_NAME = "Local\\TodoTime.ShowWindow"
EVENT_MODIFY_STATE = 0x0002
WAIT_OBJECT_0 = 0

_kernel32 = ctypes.windll.kernel32


class InstanceGuard:
    def __init__(self) -> None:
        self._mutex = _kernel32.CreateMutexW(None, False, MUTEX_NAME)
        self.already_running = _kernel32.GetLastError() == ERROR_ALREADY_EXISTS

    def signal_running_instance(self) -> None:
        handle = _kernel32.OpenEventW(EVENT_MODIFY_STATE, False, EVENT_NAME)
        if handle:
            _kernel32.SetEvent(handle)
            _kernel32.CloseHandle(handle)

    def listen_show_requests(self, callback) -> None:
        event = _kernel32.CreateEventW(None, False, False, EVENT_NAME)
        if not event:
            return

        def loop() -> None:
            while True:
                if _kernel32.WaitForSingleObject(event, 1000) == WAIT_OBJECT_0:
                    callback()

        threading.Thread(target=loop, daemon=True).start()
