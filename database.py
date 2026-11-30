import sqlite3
import json
from datetime import datetime, timezone

DB_NAME = "iot_monitoring.db"


def get_connection():
    return sqlite3.connect(DB_NAME, timeout=10)


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                temperature REAL,
                humidity REAL,
                light_level INTEGER,
                actuator_on INTEGER
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS event_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT,
                severity TEXT,
                message TEXT,
                details TEXT
            )
        """)


def current_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_telemetry(reading):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO telemetry
            (timestamp, temperature, humidity, light_level, actuator_on)
            VALUES (?, ?, ?, ?, ?)
        """, (
            reading.get("timestamp", current_timestamp()),
            reading["temperature_c"],
            reading["humidity_percent"],
            reading["light_level"],
            int(bool(reading["actuator_on"]))
        ))


def log_event(event_type, message, severity="INFO", details=None):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO event_logs
            (timestamp, event_type, severity, message, details)
            VALUES (?, ?, ?, ?, ?)
        """, (
            current_timestamp(),
            event_type,
            severity,
            message,
            json.dumps(details or {})
        ))


def get_event_logs(limit=100):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT * FROM event_logs
            ORDER BY id DESC LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]
