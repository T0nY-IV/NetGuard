import tempfile
from datetime import datetime
from database.database_manager import DatabaseManager
from database.repository import ScanRepository
from database.repositories.finding_repository import FindingRepository
from device_manager.device_repository import DeviceRepository
from database.repositories.dashboard_repository import DashboardRepository
from models.finding import Finding
from scanners.scan_models import PortResult


def test_central_database_integrity_and_migrations():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    manager = DatabaseManager(file.name)
    assert manager.integrity_check() == "ok"
    assert manager.connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert manager.connection.execute(
        "SELECT 1 FROM db_migrations WHERE version=4"
    ).fetchone()
    manager.close()


def test_database_records_survive_reopen_and_link_port_observations():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    manager = DatabaseManager(file.name)
    connection = manager.connection
    connection.execute(
        "INSERT INTO devices(ip_address, first_seen, last_seen) VALUES (?, ?, ?)",
        ("192.168.1.22", "2026-01-01", "2026-01-01"),
    )
    connection.commit()
    scan_id = ScanRepository(connection).create_scan(
        "192.168.1.0/24", "Local Network", "Running", "{}"
    )
    ScanRepository(connection).save_ports(scan_id, [
        PortResult(
            target_ip="192.168.1.22",
            port_number=443,
            state="Open",
            service_name="HTTPS",
            checked_at=datetime(2026, 1, 1),
        )
    ])
    device_id = connection.execute(
        "SELECT id FROM devices WHERE ip_address=?", ("192.168.1.22",)
    ).fetchone()[0]
    manager.close()

    reopened = DatabaseManager(file.name)
    device = reopened.connection.execute(
        "SELECT p.device_id, p.port_number FROM ports p WHERE p.target_ip=?",
        ("192.168.1.22",),
    ).fetchone()
    details = DeviceRepository(reopened.connection).get_details(device_id)
    assert device["device_id"] == device_id
    assert details["ports"][0]["port_number"] == 443
    assert details["ports"][0]["scan_id"] == scan_id
    DeviceRepository(reopened.connection).delete(device_id)
    historical_port = reopened.connection.execute(
        "SELECT device_id FROM ports WHERE target_ip=?", ("192.168.1.22",)
    ).fetchone()
    assert historical_port["device_id"] is None
    reopened.close()


def test_finding_deduplication_and_status_lifecycle():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    manager = DatabaseManager(file.name)
    repository = FindingRepository(manager.connection)
    finding = Finding(
        title="Telnet service exposed",
        description="TCP port 23 is open",
        category="Open Services",
        severity="High",
        confidence="Medium",
        affected_target="192.168.1.10:23",
        source_module="Port Scanner",
        evidence="Connection succeeded",
        recommendation="Disable Telnet",
    )
    first = repository.upsert_finding(finding)
    second = repository.upsert_finding(finding)
    assert first == second
    repository.set_status(first, "Accepted Risk")
    row = manager.connection.execute("SELECT status FROM findings WHERE id=?", (first,)).fetchone()
    assert row["status"] == "Accepted Risk"
    manager.close()


def test_dashboard_statistics_match_database():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    manager = DatabaseManager(file.name)
    manager.connection.execute(
        "INSERT INTO devices(ip_address, first_seen, last_seen, trust_status, availability_status) "
        "VALUES (?, ?, ?, ?, ?)",
        ("192.168.1.10", "2026-01-01", "2026-01-01", "Unknown", "Online"),
    )
    manager.connection.execute(
        "INSERT INTO scans(target, scan_type, start_time, status) VALUES (?, ?, ?, ?)",
        ("192.168.1.0/24", "Local Network", "2026-01-01", "Completed"),
    )
    manager.connection.execute(
        "INSERT INTO findings(title, description, severity, confidence, affected_target, "
        "category, source_module, first_detected, last_detected, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("Open port", "Port 80 open", "Low", "Medium", "192.168.1.10:80",
         "Open Services", "Scanner", "2026-01-01", "2026-01-01", "Active", "2026-01-01"),
    )
    manager.connection.commit()
    summary = DashboardRepository(manager.connection).get_summary()
    assert summary["total_devices"] == 1
    assert summary["online_devices"] == 1
    assert summary["unknown_devices"] == 1
    assert summary["total_scans"] == 1
    assert summary["active_findings"] == 1
    manager.close()
