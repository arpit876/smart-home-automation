"""
models.py - SQLite data layer for the Smart Home Automation System.
"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime

DB_PATH = "smart_home.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                device_type TEXT NOT NULL,          -- light, switch, thermostat, sensor
                mqtt_topic TEXT NOT NULL UNIQUE,     -- e.g. home/livingroom/light1
                room TEXT,
                state TEXT NOT NULL DEFAULT 'off',   -- json-ish string: "off" / "on" / "72" etc
                is_online INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
                action TEXT NOT NULL,                -- e.g. "on", "off", "set:70"
                cron_expr TEXT NOT NULL,              -- standard 5-field cron string
                enabled INTEGER NOT NULL DEFAULT 1,
                last_run TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER REFERENCES devices(id) ON DELETE CASCADE,
                event TEXT NOT NULL,
                source TEXT NOT NULL,                 -- 'manual', 'schedule', 'mqtt'
                timestamp TEXT NOT NULL
            );
            """
        )


def now():
    return datetime.utcnow().isoformat(timespec="seconds")


# ---------- Devices ----------

def add_device(name, device_type, mqtt_topic, room=""):
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO devices (name, device_type, mqtt_topic, room, state, is_online, created_at) "
            "VALUES (?, ?, ?, ?, 'off', 0, ?)",
            (name, device_type, mqtt_topic, room, now()),
        )
        return cur.lastrowid


def list_devices():
    with get_db() as db:
        return [dict(r) for r in db.execute("SELECT * FROM devices ORDER BY room, name")]


def get_device(device_id):
    with get_db() as db:
        row = db.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
        return dict(row) if row else None


def get_device_by_topic(topic):
    with get_db() as db:
        row = db.execute("SELECT * FROM devices WHERE mqtt_topic = ?", (topic,)).fetchone()
        return dict(row) if row else None


def update_device_state(device_id, state, online=None):
    with get_db() as db:
        if online is None:
            db.execute("UPDATE devices SET state = ? WHERE id = ?", (state, device_id))
        else:
            db.execute(
                "UPDATE devices SET state = ?, is_online = ? WHERE id = ?",
                (state, int(online), device_id),
            )


def delete_device(device_id):
    with get_db() as db:
        db.execute("DELETE FROM devices WHERE id = ?", (device_id,))


# ---------- Schedules ----------

def add_schedule(device_id, action, cron_expr):
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO schedules (device_id, action, cron_expr, enabled, created_at) "
            "VALUES (?, ?, ?, 1, ?)",
            (device_id, action, cron_expr, now()),
        )
        return cur.lastrowid


def list_schedules():
    with get_db() as db:
        rows = db.execute(
            """SELECT schedules.*, devices.name as device_name
               FROM schedules JOIN devices ON schedules.device_id = devices.id
               ORDER BY schedules.id DESC"""
        ).fetchall()
        return [dict(r) for r in rows]


def set_schedule_enabled(schedule_id, enabled):
    with get_db() as db:
        db.execute("UPDATE schedules SET enabled = ? WHERE id = ?", (int(enabled), schedule_id))


def mark_schedule_run(schedule_id):
    with get_db() as db:
        db.execute("UPDATE schedules SET last_run = ? WHERE id = ?", (now(), schedule_id))


def delete_schedule(schedule_id):
    with get_db() as db:
        db.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,))


# ---------- Activity log ----------

def log_event(device_id, event, source):
    with get_db() as db:
        db.execute(
            "INSERT INTO activity_log (device_id, event, source, timestamp) VALUES (?, ?, ?, ?)",
            (device_id, event, source, now()),
        )


def recent_activity(limit=25):
    with get_db() as db:
        rows = db.execute(
            """SELECT activity_log.*, devices.name as device_name
               FROM activity_log LEFT JOIN devices ON activity_log.device_id = devices.id
               ORDER BY activity_log.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
