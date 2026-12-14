import sqlite3
from typing import Callable, Dict


MIGRATIONS: Dict[int, Callable[[sqlite3.Connection], None]] = {}


def migration(version: int):
    def decorator(function: Callable):
        MIGRATIONS[version] = function
        return function
    return decorator


@migration(1)
def migration_1(connection: sqlite3.Connection) -> None:
    return None


@migration(2)
def migration_2(connection: sqlite3.Connection) -> None:
    scan_columns = {row["name"] for row in connection.execute("PRAGMA table_info(scans)").fetchall()}
    if "summary" not in scan_columns:
        connection.execute("ALTER TABLE scans ADD COLUMN summary TEXT")

    finding_columns = {row["name"] for row in connection.execute("PRAGMA table_info(findings)").fetchall()}
    additions = {
        "category": "TEXT DEFAULT 'Other'",
        "source_module": "TEXT DEFAULT 'Unknown'",
        "first_detected": "TEXT",
        "last_detected": "TEXT",
        "status": "TEXT DEFAULT 'Active'",
    }
    for name, definition in additions.items():
        if name not in finding_columns:
            connection.execute(f"ALTER TABLE findings ADD COLUMN {name} {definition}")
    connection.execute(
        "UPDATE findings SET category=COALESCE(category, 'Other'), "
        "source_module=COALESCE(source_module, 'Unknown'), "
        "first_detected=COALESCE(first_detected, created_at), "
        "last_detected=COALESCE(last_detected, created_at), "
        "status=COALESCE(status, 'Active') "
        "WHERE 1=1"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_scans_status ON scans(status)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_scans_start ON scans(start_time)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings(severity)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_ports_target ON ports(target_ip, port_number)")


@migration(3)
def migration_3(connection: sqlite3.Connection) -> None:
    connection.execute(
        "CREATE TABLE IF NOT EXISTS reports "
        "(id INTEGER PRIMARY KEY AUTOINCREMENT, report_type TEXT NOT NULL, "
        "report_title TEXT NOT NULL, created_at TEXT NOT NULL, file_name TEXT NOT NULL, "
        "file_path TEXT, related_scan_id INTEGER, status TEXT NOT NULL, file_size INTEGER DEFAULT 0)"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_reports_created ON reports(created_at)")


@migration(4)
def migration_4(connection: sqlite3.Connection) -> None:
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_ports_device_checked "
        "ON ports(device_id, last_checked)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_monitoring_device_checked "
        "ON device_monitoring(device_id, checked_at)"
    )


class MigrationManager:
    def apply_all(self, connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS db_migrations "
            "(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        applied = {
            row["version"]
            for row in connection.execute("SELECT version FROM db_migrations").fetchall()
        }
        for version in sorted(MIGRATIONS):
            if version not in applied:
                MIGRATIONS[version](connection)
                connection.execute(
                    "INSERT INTO db_migrations(version, applied_at) "
                    "VALUES (?, datetime('now'))",
                    (version,),
                )
        connection.commit()
