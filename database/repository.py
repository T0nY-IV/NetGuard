import sqlite3
from datetime import datetime
from typing import Iterable
from database.repositories.finding_repository import FindingRepository


class ScanRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def create_scan(self, target: str, scan_type: str, status: str, configuration: str) -> int:
        cursor = self.connection.execute(
            "INSERT INTO scans(target, scan_type, start_time, status, configuration) "
            "VALUES (?, ?, ?, ?, ?)",
            (target, scan_type, datetime.now().isoformat(), status, configuration),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def finish_scan(self, scan_id: int, status: str) -> None:
        self.connection.execute(
            "UPDATE scans SET end_time = ?, status = ? WHERE id = ?",
            (datetime.now().isoformat(), status, scan_id),
        )
        self.connection.commit()

    def save_devices(self, scan_id: int, devices: Iterable) -> None:
        now = datetime.now().isoformat()
        for device in devices:
            cursor = self.connection.execute(
                "SELECT id FROM devices WHERE ip_address = ?",
                (device.ip_address,),
            )
            row = cursor.fetchone()
            if row:
                self.connection.execute(
                    "UPDATE devices SET mac_address = COALESCE(?, mac_address), "
                    "hostname = COALESCE(?, hostname), last_seen = ?, "
                    "availability_status = 'Online', last_available = ?, "
                    "last_status_change = CASE WHEN availability_status != 'Online' "
                    "THEN ? ELSE last_status_change END WHERE id = ?",
                    (device.mac_address, device.hostname, now, now, now, row["id"]),
                )
            else:
                cursor = self.connection.execute(
                    "INSERT INTO devices(ip_address, mac_address, hostname, device_type, "
                    "availability_status, first_seen, last_seen, last_available, "
                    "last_status_change, notes) VALUES (?, ?, ?, ?, 'Online', ?, ?, ?, ?, '')",
                    (
                        device.ip_address,
                        device.mac_address,
                        device.hostname,
                        "Unknown",
                        now,
                        now,
                        now,
                        now,
                    ),
                )
        self.connection.commit()

    def save_ports(self, scan_id: int, ports: Iterable) -> None:
        for port in ports:
            device = self.connection.execute(
                "SELECT id FROM devices WHERE ip_address = ? ORDER BY last_seen DESC LIMIT 1",
                (port.target_ip,),
            ).fetchone()
            self.connection.execute(
                "INSERT INTO ports(scan_id, target_ip, port_number, protocol, state, "
                "service_name, response_time_ms, last_checked, device_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    scan_id,
                    port.target_ip,
                    port.port_number,
                    port.protocol,
                    port.state,
                    port.service_name,
                    port.response_time_ms,
                    port.checked_at.isoformat(),
                    device["id"] if device else None,
                ),
            )
        self.connection.commit()

    def save_findings(self, scan_id: int, findings: Iterable) -> None:
        now = datetime.now().isoformat()
        for finding in findings:
            self.connection.execute(
                "INSERT INTO findings(scan_id, title, description, severity, confidence, "
                "evidence, recommendation, affected_target, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    scan_id,
                    finding.title,
                    finding.description,
                    finding.severity,
                    finding.confidence,
                    finding.evidence,
                    finding.recommendation,
                    finding.affected_target,
                    now,
                ),
            )
        self.connection.commit()

    def save_wifi_assessment(self, ssid: str, bssid: str, assessment) -> int:
        now = datetime.now().isoformat()
        network_id = None
        row = self.connection.execute(
            "SELECT id FROM wifi_networks WHERE ssid IS ? AND bssid IS ?",
            (ssid, bssid),
        ).fetchone()
        if row:
            network_id = row["id"]
            self.connection.execute(
                "UPDATE wifi_networks SET security_protocol=?, frequency=?, "
                "signal_strength=?, last_seen=? WHERE id=?",
                (
                    assessment.security_protocol,
                    None,
                    None,
                    now,
                    network_id,
                ),
            )
        else:
            cursor = self.connection.execute(
                "INSERT INTO wifi_networks(ssid, bssid, security_protocol, frequency, "
                "signal_strength, first_seen, last_seen) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ssid, bssid, assessment.security_protocol, None, None, now, now),
            )
            network_id = cursor.lastrowid
        cursor = self.connection.execute(
            "INSERT INTO wifi_security_assessments(network_id, mfpc, mfpr, pmf_status, "
            "negotiated_pmf, security_protocol, evidence_source, confidence, "
            "assessment_status, android_version, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                network_id,
                1 if assessment.mfpc is True else 0 if assessment.mfpc is False else None,
                1 if assessment.mfpr is True else 0 if assessment.mfpr is False else None,
                assessment.pmf_status,
                None,
                assessment.security_protocol,
                assessment.evidence_source,
                assessment.confidence,
                assessment.pmf_status,
                None,
                now,
            ),
        )
        self.connection.commit()
        finding = None
        if assessment.pmf_status in ("PMF Disabled", "Inconsistent Configuration"):
            from models.finding import Finding
            finding = Finding(
                title=f"Wi-Fi PMF: {assessment.pmf_status}",
                description=assessment.pmf_status,
                category="Wi-Fi Security",
                severity="Medium" if assessment.pmf_status == "PMF Disabled" else "High",
                confidence=assessment.confidence,
                affected_target=ssid or bssid or "Unknown Wi-Fi network",
                source_module="Wi-Fi Security",
                evidence=assessment.evidence_source,
                recommendation="; ".join(assessment.recommendations),
                status="New",
            )
            FindingRepository(self.connection).upsert_finding(finding)
        return int(cursor.lastrowid)

    def save_lab_assessment(self, lab) -> int:
        cursor = self.connection.execute(
            "INSERT INTO wifi_lab_assessments(access_point_model, manufacturer, "
            "firmware_version, security_mode, configured_pmf, client_device, "
            "android_version, expected_behavior, observed_behavior, router_logs, "
            "test_result, notes, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                lab.access_point_model,
                lab.manufacturer,
                lab.firmware_version,
                lab.security_mode,
                lab.configured_pmf,
                lab.client_device,
                lab.android_version,
                lab.expected_behavior,
                lab.observed_behavior,
                lab.router_logs,
                lab.test_result,
                lab.notes,
                lab.created_at.isoformat(),
            ),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def get_wifi_assessment_history(self, limit: int = 50) -> list:
        rows = self.connection.execute(
            "SELECT * FROM wifi_security_assessments "
            "ORDER BY created_at DESC LIMIT ?",
            (max(1, min(limit, 500)),),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_wifi_lab_history(self, limit: int = 50) -> list:
        rows = self.connection.execute(
            "SELECT * FROM wifi_lab_assessments "
            "ORDER BY created_at DESC LIMIT ?",
            (max(1, min(limit, 500)),),
        ).fetchall()
        return [dict(row) for row in rows]
