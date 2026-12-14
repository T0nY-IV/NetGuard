import sqlite3


class ReportData:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def comprehensive(self) -> dict:
        return {
            "scans": self._rows("SELECT * FROM scans ORDER BY start_time DESC"),
            "devices": self._rows("SELECT * FROM devices ORDER BY last_seen DESC"),
            "ports": self._rows("SELECT * FROM ports ORDER BY last_checked DESC"),
            "findings": self._active_findings(),
            "wifi_assessments": self._rows(
                "SELECT * FROM wifi_security_assessments ORDER BY created_at DESC"
            ),
            "device_events": self._rows(
                "SELECT * FROM device_events ORDER BY created_at DESC LIMIT 100"
            ),
        }

    def network_scan(self, scan_id=None) -> dict:
        if scan_id is not None:
            scan_rows = self._rows("SELECT * FROM scans WHERE id=? LIMIT 1", (scan_id,))
            scan = scan_rows[0] if scan_rows else None
            ports = self._rows(
                "SELECT * FROM ports WHERE scan_id=? ORDER BY target_ip, port_number",
                (scan_id,),
            )
            findings = self._rows(
                "SELECT * FROM findings WHERE scan_id=? ORDER BY created_at DESC",
                (scan_id,),
            )
        else:
            scan_rows = self._rows("SELECT * FROM scans ORDER BY start_time DESC LIMIT 1")
            scan = scan_rows[0] if scan_rows else None
            ports = self._rows("SELECT * FROM ports ORDER BY last_checked DESC")
            findings = self._active_findings()
        return {
            "scan": scan,
            "ports": ports,
            "findings": findings,
            "devices": self._rows("SELECT * FROM devices ORDER BY last_seen DESC"),
        }

    def wifi(self, assessment_id=None) -> dict:
        if assessment_id is not None:
            rows = self._rows(
                "SELECT * FROM wifi_security_assessments WHERE id=? LIMIT 1",
                (assessment_id,),
            )
        else:
            rows = self._rows(
                "SELECT * FROM wifi_security_assessments ORDER BY created_at DESC LIMIT 1"
            )
        return {
            "assessment": rows[0] if rows else None,
            "findings": self._active_findings(category="Wi-Fi Security"),
        }

    def devices(self) -> dict:
        devices = self._rows("SELECT * FROM devices ORDER BY last_seen DESC")
        findings = self._active_findings()
        return {
            "devices": devices,
            "findings": findings,
            "ports": self._rows("SELECT * FROM ports ORDER BY last_checked DESC"),
        }

    def _active_findings(self, category=None) -> list:
        if category:
            return self._rows(
                "SELECT * FROM findings "
                "WHERE COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk') "
                "AND category=? ORDER BY created_at DESC",
                (category,),
            )
        return self._rows(
            "SELECT * FROM findings "
            "WHERE COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk') "
            "ORDER BY created_at DESC"
        )

    def _rows(self, query: str, params=()) -> list:
        rows = self.connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]
