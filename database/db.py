import sqlite3
from pathlib import Path
from database.migration_manager import MigrationManager


SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect_database(database_path: str) -> sqlite3.Connection:
    Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    initialize_database(connection)
    return connection


def initialize_database(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    existing = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(devices)").fetchall()
    }
    migrations = {
        "ipv6_address": "TEXT",
        "manufacturer": "TEXT",
        "classification_confidence": "TEXT",
        "trust_status": "TEXT",
        "availability_status": "TEXT",
        "last_available": "TEXT",
        "last_status_change": "TEXT",
        "discovery_source": "TEXT",
    }
    for column, column_type in migrations.items():
        if column not in existing:
            connection.execute(f"ALTER TABLE devices ADD COLUMN {column} {column_type}")
    connection.execute(
        "UPDATE devices SET trust_status = CASE "
        "WHEN trusted = 1 THEN 'Trusted' ELSE 'Unknown' END "
        "WHERE trust_status IS NULL"
    )
    connection.execute(
        "UPDATE devices SET availability_status = 'Unknown' "
        "WHERE availability_status IS NULL"
    )
    connection.execute(
        "UPDATE devices SET discovery_source = 'Legacy discovery' "
        "WHERE discovery_source IS NULL"
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_devices_ip ON devices(ip_address)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_devices_mac ON devices(mac_address)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_devices_status ON devices(availability_status)")
    MigrationManager().apply_all(connection)
    connection.commit()
