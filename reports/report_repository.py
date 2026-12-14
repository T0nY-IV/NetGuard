import sqlite3
from datetime import datetime
from typing import Optional


class ReportRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def create(self, report_type: str, title: str, file_name: str,
               file_path: str, related_scan_id: Optional[int] = None,
               status: str = "Generated", file_size: int = 0) -> int:
        cursor = self.connection.execute(
            "INSERT INTO reports(report_type, report_title, created_at, file_name, "
            "file_path, related_scan_id, status, file_size) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                report_type,
                title,
                datetime.now().isoformat(),
                file_name,
                file_path,
                related_scan_id,
                status,
                file_size,
            ),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def update_status(self, report_id: int, status: str, file_path: str = None,
                      file_size: int = None) -> None:
        fields = ["status=?"]
        values = [status]
        if file_path is not None:
            fields.append("file_path=?")
            values.append(file_path)
        if file_size is not None:
            fields.append("file_size=?")
            values.append(file_size)
        values.append(report_id)
        self.connection.execute(
            f"UPDATE reports SET {', '.join(fields)} WHERE id=?",
            tuple(values),
        )
        self.connection.commit()

    def update_file_path(self, report_id: int, file_name: str, file_path: str) -> None:
        self.connection.execute(
            "UPDATE reports SET file_name=?, file_path=? WHERE id=?",
            (file_name, file_path, report_id),
        )
        self.connection.commit()

    def history(self, limit: int = 100) -> list:
        rows = self.connection.execute(
            "SELECT * FROM reports ORDER BY created_at DESC LIMIT ?",
            (max(1, min(limit, 500)),),
        ).fetchall()
        return [dict(row) for row in rows]

    def get(self, report_id: int):
        row = self.connection.execute(
            "SELECT * FROM reports WHERE id=?",
            (report_id,),
        ).fetchone()
        return dict(row) if row else None

    def delete(self, report_id: int) -> Optional[str]:
        row = self.get(report_id)
        if not row:
            return None
        file_path = row.get("file_path")
        self.connection.execute("DELETE FROM reports WHERE id=?", (report_id,))
        self.connection.commit()
        return file_path
