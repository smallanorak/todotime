"""开机自启：写 HKCU 注册表 Run 项。"""
import os
import sys
import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "TodoTime"


def installed_exe() -> str | None:
    """已安装的 TodoTime.exe 路径（开发环境里就用它，别把解释器写进注册表）。"""
    local = os.environ.get("LOCALAPPDATA") or ""
    for candidate in (
        os.path.join(local, "Programs", "TodoTime", "TodoTime.exe"),
        r"D:\TodoTime\TodoTime.exe",
        os.path.join(local, "TodoTime", "TodoTime.exe"),
    ):
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def launch_command() -> str | None:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --silent'
    exe = installed_exe()
    if exe:
        return f'"{exe}" --silent'
    return None  # 直接跑源码时不要污染开机启动项


def enable() -> None:
    command = launch_command()
    if not command:
        return
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command)


def disable() -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, VALUE_NAME)
    except OSError:
        pass


def sync(enabled: bool) -> None:
    if enabled:
        enable()
    else:
        disable()
