import sqlite3
from datetime import datetime


class FindingRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def upsert_finding(self, finding, scan_id=None, device_id=None) -> int:
        now = datetime.now().isoformat()
        key_title = finding.title.strip().lower()
        key_target = (finding.affected_target or "").strip().lower()
        row = self.connection.execute(
            "SELECT id FROM findings WHERE LOWER(title)=? "
            "AND LOWER(COALESCE(affected_target,''))=? "
            "AND COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk') "
            "LIMIT 1",
            (key_title, key_target),
        ).fetchone()
        if row:
            finding_id = row["id"]
            self.connection.execute(
                "UPDATE findings SET description=?, severity=?, confidence=?, evidence=?, "
                "recommendation=?, category=?, source_module=?, status='Active', "
                "last_detected=? WHERE id=?",
                (
                    finding.description,
                    finding.severity,
                    finding.confidence,
                    finding.evidence,
                    finding.recommendation,
                    finding.category,
                    finding.source_module,
                    now,
                    finding_id,
                ),
            )
        else:
            cursor = self.connection.execute(
                "INSERT INTO findings(scan_id, title, description, severity, confidence, "
                "evidence, recommendation, affected_target, category, source_module, "
                "first_detected, last_detected, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?)",
                (
                    scan_id,
                    finding.title,
                    finding.description,
                    finding.severity,
                    finding.confidence,
                    finding.evidence,
                    finding.recommendation,
                    finding.affected_target,
                    finding.category,
                    finding.source_module,
                    now,
                    now,
                    now,
                ),
            )
            finding_id = cursor.lastrowid
        self.connection.commit()
        return int(finding_id)

    def set_status(self, finding_id: int, status: str) -> None:
        if status not in ("New", "Active", "Resolved", "Accepted Risk"):
            raise ValueError("Invalid finding status.")
        self.connection.execute(
            "UPDATE findings SET status=? WHERE id=?",
            (status, finding_id),
        )
        self.connection.commit()

    def get_active(self, limit: int = 500) -> list:
        rows = self.connection.execute(
            "SELECT * FROM findings "
            "WHERE COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk') "
            "ORDER BY created_at DESC LIMIT ?",
            (max(1, min(limit, 1000)),),
        ).fetchall()
        return [dict(row) for row in rows]
