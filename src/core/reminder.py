"""待办状态判定与时间展示。"""
from datetime import datetime, timedelta

OVERDUE = "overdue"
SOON = "soon"
NORMAL = "normal"
DONE = "done"

STATUS_ORDER = {OVERDUE: 0, SOON: 1, NORMAL: 2, DONE: 3}


def status_of(todo: dict, now: datetime, advance_minutes: int) -> str:
    if todo["finished"]:
        return DONE
    if now >= todo["due"]:
        return OVERDUE
    if advance_minutes > 0 and now >= todo["due"] - timedelta(minutes=advance_minutes):
        return SOON
    return NORMAL


def needs_remind(todo: dict, now: datetime, advance_minutes: int) -> bool:
    if todo["finished"]:
        return False
    if advance_minutes <= 0:
        return now >= todo["due"]
    return now >= todo["due"] - timedelta(minutes=advance_minutes)


def should_remind(todo: dict, now: datetime, advance_minutes: int) -> bool:
    """是否现在应该弹窗：进入提醒窗口且不在「稍后提醒」冷却中。"""
    if not needs_remind(todo, now, advance_minutes):
        return False
    snooze = todo.get("snooze_until")
    if snooze is not None and now < snooze:
        return False
    return True


def next_trigger_time(todo: dict, now: datetime, advance_minutes: int,
                      interval_minutes: int) -> datetime | None:
    """推算下一次需要检查该待办的时间。

    首次提醒点为 `due - advance`；稍后提醒会覆盖为 `snooze_until`；
    已经提醒过但未处理的任务，每 `interval_minutes` 再提醒一次。
    """
    if todo["finished"]:
        return None
    base = todo["due"] - timedelta(minutes=advance_minutes) if advance_minutes > 0 else todo["due"]
    candidate = base
    snooze = todo.get("snooze_until")
    if snooze is not None and snooze > candidate:
        candidate = snooze
    last = todo.get("last_notified_at")
    if last is not None and last >= base:
        next_nag = last + timedelta(minutes=max(1, interval_minutes))
        if next_nag > candidate:
            candidate = next_nag
    return candidate


def sort_key(todo: dict, now: datetime, advance_minutes: int):
    status = status_of(todo, now, advance_minutes)
    if status == DONE:
        return (STATUS_ORDER[status], -todo["due"].timestamp())
    return (STATUS_ORDER[status], todo["due"].timestamp())


def fmt_due(due: datetime, now: datetime) -> str:
    """今天 20:00 / 明天 10:00 / 12月20日 09:00"""
    days = (due.date() - now.date()).days
    clock = due.strftime("%H:%M")
    if days == 0:
        return f"今天 {clock}"
    if days == 1:
        return f"明天 {clock}"
    if days == -1:
        return f"昨天 {clock}"
    if days == 2:
        return f"后天 {clock}"
    if due.year == now.year:
        return f"{due.month}月{due.day}日 {clock}"
    return f"{due.year}年{due.month}月{due.day}日 {clock}"


def humanize_delta(due: datetime, now: datetime) -> str:
    """已超时 2 小时 / 还有 45 分钟"""
    seconds = (due - now).total_seconds()
    overdue = seconds < 0
    seconds = abs(seconds)
    minutes = int(seconds // 60)
    if minutes < 1:
        text = "不到 1 分钟"
    elif minutes < 60:
        text = f"{minutes} 分钟"
    elif minutes < 60 * 24:
        hours = minutes // 60
        text = f"{hours} 小时"
    else:
        text = f"{minutes // (60 * 24)} 天"
    return f"已超时 {text}" if overdue else f"还有 {text}"
