import tempfile
import sqlite3

from database.db import connect_database
from database.repository import ScanRepository
from scanners.scan_models import Finding, PortResult
from wifi_security.lab_validator import LabAssessment


def test_database_persists_scan_port_and_finding():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as file:
        path = file.name
    connection = connect_database(path)
    repository = ScanRepository(connection)
    scan_id = repository.create_scan("127.0.0.1", "External Target", "Running", "{}")
    repository.save_ports(scan_id, [
        PortResult(target_ip="127.0.0.1", port_number=80, state="Open", service_name="HTTP")
    ])
    repository.save_findings(scan_id, [
        Finding(title="HTTP observation", description="Test", affected_target="127.0.0.1")
    ])
    repository.finish_scan(scan_id, "Completed")

    row = connection.execute("SELECT status FROM scans WHERE id = ?", (scan_id,)).fetchone()
    assert row["status"] == "Completed"
    assert connection.execute("SELECT COUNT(*) AS count FROM ports").fetchone()["count"] == 1
    assert connection.execute("SELECT COUNT(*) AS count FROM findings").fetchone()["count"] == 1


def test_database_persists_wifi_lab_assessment():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as file:
        path = file.name
    connection = connect_database(path)
    repository = ScanRepository(connection)
    lab = LabAssessment(
        access_point_model="Test AP",
        manufacturer="Test",
        security_mode="WPA3",
        configured_pmf="Required",
        test_result="Configuration matches expected behavior",
        created_at=__import__("datetime").datetime.now(),
    )
    lab_id = repository.save_lab_assessment(lab)
    history = repository.get_wifi_lab_history()
    assert lab_id > 0
    assert history[0]["access_point_model"] == "Test AP"


def test_database_migration_preserves_existing_device():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as file:
        path = file.name
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE devices (id INTEGER PRIMARY KEY, ip_address TEXT, mac_address TEXT, "
        "hostname TEXT, device_type TEXT, custom_name TEXT, trusted INTEGER, "
        "first_seen TEXT, last_seen TEXT, notes TEXT)"
    )
    connection.execute(
        "INSERT INTO devices(ip_address, mac_address, hostname, device_type, custom_name, "
        "trusted, first_seen, last_seen, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("192.168.1.20", "AA:BB:CC:DD:EE:20", "old-host", "Unknown", "Preserved",
         1, "2026-01-01", "2026-01-01", "Keep"),
    )
    connection.commit()
    connection.close()

    connection = connect_database(path)
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(devices)").fetchall()}
    row = connection.execute("SELECT * FROM devices").fetchone()
    assert "trust_status" in columns
    assert "availability_status" in columns
    assert row["custom_name"] == "Preserved"
    assert row["trust_status"] == "Trusted"
