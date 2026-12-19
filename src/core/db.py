"""本地 SQLite 存储层：待办表 + 配置表。"""
import sqlite3
from datetime import datetime

from . import repeat
from .paths import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS todo (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    title          TEXT    NOT NULL,
    remark         TEXT    DEFAULT '',
    due_time       TEXT    NOT NULL,
    finished       INTEGER DEFAULT 0,
    create_time    TEXT    NOT NULL,
    repeat_rule    TEXT    DEFAULT '',
    repeat_clock   TEXT    DEFAULT '',
    repeat_weekday INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS config (
    key   TEXT PRIMARY KEY,
    value TEXT
);
"""

DEFAULT_CONFIG = {
    "auto_start": "1",        # 开机自动检查
    "advance_minutes": "30",  # 提前提醒分钟数，0 表示只在超时后提醒
    "poll_minutes": "30",     # 后台轮询间隔，0 表示不轮询
    "sound": "1",             # 提醒提示音
}

TIME_FMT = "%Y-%m-%d %H:%M"

_conn: sqlite3.Connection | None = None


def init() -> sqlite3.Connection:
    global _conn
    if _conn is not None:
        return _conn
    _conn = sqlite3.connect(DB_PATH)
    _conn.row_factory = sqlite3.Row
    _conn.executescript(SCHEMA)
    _migrate(_conn)
    for key, value in DEFAULT_CONFIG.items():
        _conn.execute("INSERT OR IGNORE INTO config(key, value) VALUES(?, ?)", (key, value))
    _conn.commit()
    return _conn


def _migrate(conn: sqlite3.Connection) -> None:
    """老库补上周期任务的三列。"""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(todo)")}
    for name, decl in (
        ("repeat_rule", "TEXT DEFAULT ''"),
        ("repeat_clock", "TEXT DEFAULT ''"),
        ("repeat_weekday", "INTEGER DEFAULT 0"),
    ):
        if name not in columns:
            conn.execute(f"ALTER TABLE todo ADD COLUMN {name} {decl}")
    conn.commit()


def _db() -> sqlite3.Connection:
    return init()


# ---------------------------------------------------------------- 待办
def _row_to_model(row: sqlite3.Row) -> dict:
    keys = row.keys()
    rule = (row["repeat_rule"] or "") if "repeat_rule" in keys else ""
    return {
        "id": row["id"],
        "title": row["title"],
        "remark": row["remark"] or "",
        "due": datetime.strptime(row["due_time"], TIME_FMT),
        "due_text": row["due_time"],
        "finished": bool(row["finished"]),
        "create_time": row["create_time"],
        "repeat": rule,
        "clock": (row["repeat_clock"] or "") if "repeat_clock" in keys else "",
        "weekday": int((row["repeat_weekday"] or 0) if "repeat_weekday" in keys else 0),
    }


def list_todos() -> list[dict]:
    rows = _db().execute("SELECT * FROM todo ORDER BY due_time ASC, id ASC").fetchall()
    return [_row_to_model(r) for r in rows]


def get_todo(todo_id: int) -> dict | None:
    row = _db().execute("SELECT * FROM todo WHERE id=?", (todo_id,)).fetchone()
    return _row_to_model(row) if row else None


def add_todo(title: str, remark: str, due: datetime, repeat_rule: str = "",
             clock: str = "", weekday: int = 0) -> int:
    cur = _db().execute(
        "INSERT INTO todo(title, remark, due_time, finished, create_time,"
        " repeat_rule, repeat_clock, repeat_weekday) VALUES(?,?,?,0,?,?,?,?)",
        (title, remark, due.strftime(TIME_FMT), datetime.now().strftime(TIME_FMT),
         repeat_rule, clock, weekday),
    )
    _db().commit()
    return cur.lastrowid


def update_todo(todo_id: int, title: str, remark: str, due: datetime,
                repeat_rule: str = "", clock: str = "", weekday: int = 0) -> None:
    _db().execute(
        "UPDATE todo SET title=?, remark=?, due_time=?, repeat_rule=?, repeat_clock=?,"
        " repeat_weekday=?, finished=0 WHERE id=?",
        (title, remark, due.strftime(TIME_FMT), repeat_rule, clock, weekday, todo_id),
    )
    _db().commit()


def set_finished(todo_id: int, finished: bool) -> None:
    _db().execute("UPDATE todo SET finished=? WHERE id=?", (1 if finished else 0, todo_id))
    _db().commit()


def complete_or_roll(todo_id: int) -> tuple[bool, datetime | None]:
    """勾选完成：周期任务滚到下一次，一次性任务标记完成。

    返回 (是否周期任务, 下一次到期时间)。
    """
    todo = get_todo(todo_id)
    if todo is None:
        return False, None
    if not repeat.is_repeat(todo["repeat"]):
        set_finished(todo_id, True)
        return False, None
    nxt = repeat.next_occurrence(todo["repeat"], todo["clock"], todo["weekday"],
                                 max(datetime.now(), todo["due"]))
    _db().execute(
        "UPDATE todo SET due_time=?, finished=0 WHERE id=?",
        (nxt.strftime(TIME_FMT), todo_id),
    )
    _db().commit()
    return True, nxt


def delete_todo(todo_id: int) -> None:
    _db().execute("DELETE FROM todo WHERE id=?", (todo_id,))
    _db().commit()


def clear_all() -> None:
    _db().execute("DELETE FROM todo")
    _db().commit()


def backup_json(path: str) -> None:
    """把待办导出成可读的 JSON 备份。"""
    import json

    data = [
        {
            "title": t["title"],
            "remark": t["remark"],
            "due": t["due"].strftime(TIME_FMT),
            "finished": t["finished"],
            "repeat": t["repeat"],
            "clock": t["clock"],
            "weekday": t["weekday"],
        }
        for t in list_todos()
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- 配置
def get_config(key: str, default: str = "") -> str:
    row = _db().execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
    if row is None:
        return DEFAULT_CONFIG.get(key, default)
    return row["value"] if row["value"] is not None else default


def set_config(key: str, value: str) -> None:
    _db().execute("INSERT INTO config(key, value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=?", (key, value, value))
    _db().commit()


def get_int(key: str) -> int:
    try:
        return int(get_config(key, DEFAULT_CONFIG.get(key, "0")))
    except (TypeError, ValueError):
        return 0


def get_bool(key: str) -> bool:
    return get_config(key, "1") == "1"


def set_bool(key: str, value: bool) -> None:
    set_config(key, "1" if value else "0")
