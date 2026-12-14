import sqlite3


class DashboardRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def get_summary(self) -> dict:
        def scalar(query: str, params=()):
            row = self.connection.execute(query, params).fetchone()
            return row[0] if row else 0

        finding_counts = {}
        for severity in ("Critical", "High", "Medium", "Low", "Informational"):
            finding_counts[severity] = scalar(
                "SELECT COUNT(*) FROM findings "
                "WHERE severity=? AND COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk')",
                (severity,),
            )
        return {
            "total_devices": scalar("SELECT COUNT(*) FROM devices"),
            "online_devices": scalar(
                "SELECT COUNT(*) FROM devices WHERE availability_status='Online'"
            ),
            "unknown_devices": scalar(
                "SELECT COUNT(*) FROM devices WHERE trust_status='Unknown'"
            ),
            "total_scans": scalar("SELECT COUNT(*) FROM scans"),
            "active_findings": scalar(
                "SELECT COUNT(*) FROM findings "
                "WHERE COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk')"
            ),
            "finding_counts": finding_counts,
            "open_ports": scalar(
                "SELECT COUNT(*) FROM ports WHERE state='Open'"
            ),
        }

    def get_recent_scans(self, limit: int = 10) -> list:
        rows = self.connection.execute(
            "SELECT id, target, scan_type, start_time, end_time, status "
            "FROM scans ORDER BY start_time DESC LIMIT ?",
            (max(1, min(limit, 100)),),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_recent_events(self, limit: int = 20) -> list:
        rows = self.connection.execute(
            "SELECT id, device_id, event_type, description, created_at "
            "FROM device_events ORDER BY created_at DESC LIMIT ?",
            (max(1, min(limit, 100)),),
        ).fetchall()
        return [dict(row) for row in rows]
