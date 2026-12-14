import sqlite3
from datetime import datetime


class DeviceHistory:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def record(self, device_id: int, event_type: str, description: str,
               previous_value=None, new_value=None) -> int:
        cursor = self.connection.execute(
            "INSERT INTO device_events(device_id, event_type, description, "
            "previous_value, new_value, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                device_id,
                event_type,
                description,
                None if previous_value is None else str(previous_value),
                None if new_value is None else str(new_value),
                datetime.now().isoformat(),
            ),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def get_for_device(self, device_id: int, event_type=None, limit: int = 100) -> list:
        if event_type:
            rows = self.connection.execute(
                "SELECT * FROM device_events WHERE device_id=? AND event_type=? "
                "ORDER BY created_at DESC LIMIT ?",
                (device_id, event_type, max(1, min(limit, 500))),
            ).fetchall()
        else:
            rows = self.connection.execute(
                "SELECT * FROM device_events WHERE device_id=? "
                "ORDER BY created_at DESC LIMIT ?",
                (device_id, max(1, min(limit, 500))),
            ).fetchall()
        return [dict(row) for row in rows]
