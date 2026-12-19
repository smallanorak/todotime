"""周期任务：规则定义与「下一次到期时间」推算。"""
from datetime import datetime, timedelta

NONE = ""
DAILY = "daily"
WEEKLY = "weekly"
WORKDAY = "workday"

WEEKDAY_NAMES = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
WEEKDAY_SHORT = ("一", "二", "三", "四", "五", "六", "日")

# 顺序即界面上的顺序
RULES = (
    (NONE, "单次"),
    (DAILY, "每天"),
    (WEEKLY, "每周"),
    (WORKDAY, "工作日"),
)

DEFAULT_CLOCK = "09:00"


def is_repeat(rule: str | None) -> bool:
    return bool(rule)


def next_occurrence(rule: str, clock: str, weekday: int, after: datetime) -> datetime:
    """严格晚于 after 的下一次到期时间。clock 形如 06:00，weekday 0=周一。"""
    clock = clock or DEFAULT_CLOCK
    try:
        hour, minute = (int(x) for x in clock.split(":"))
    except (ValueError, AttributeError):
        hour, minute = 9, 0
    base = after.replace(hour=hour, minute=minute, second=0, microsecond=0)

    if rule == DAILY:
        return base if base > after else base + timedelta(days=1)

    if rule == WORKDAY:
        for offset in range(0, 8):
            cand = base + timedelta(days=offset)
            if cand > after and cand.weekday() < 5:
                return cand
        return base + timedelta(days=1)

    if rule == WEEKLY:
        for offset in range(0, 8):
            cand = base + timedelta(days=offset)
            if cand > after and cand.weekday() == (weekday or 0):
                return cand
        return base + timedelta(days=7)

    return base


def label(rule: str, clock: str, weekday: int = 0) -> str:
    """每天 06:00 / 工作日 06:00 / 每周五 18:00"""
    clock = clock or DEFAULT_CLOCK
    if rule == DAILY:
        return f"每天 {clock}"
    if rule == WORKDAY:
        return f"工作日 {clock}"
    if rule == WEEKLY:
        return f"每{WEEKDAY_NAMES[(weekday or 0) % 7]} {clock}"
    return ""


def describe(todo: dict) -> str:
    rule = todo.get("repeat") or ""
    if not rule:
        return ""
    return "↻ " + label(rule, todo.get("clock") or DEFAULT_CLOCK, todo.get("weekday") or 0)
