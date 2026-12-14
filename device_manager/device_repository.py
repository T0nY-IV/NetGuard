import sqlite3
from datetime import datetime
from typing import Iterable, Optional


class DeviceRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def find_by_mac(self, mac_address: Optional[str]):
        if not mac_address:
            return None
        return self.connection.execute(
            "SELECT * FROM devices WHERE LOWER(mac_address) = LOWER(?)",
            (mac_address,),
        ).fetchone()

    def find_by_ip(self, ip_address: str):
        return self.connection.execute(
            "SELECT * FROM devices WHERE ip_address = ?",
            (ip_address,),
        ).fetchone()

    def get_all(self) -> list:
        rows = self.connection.execute(
            "SELECT * FROM devices ORDER BY last_seen DESC"
        ).fetchall()
        return [dict(row) for row in rows]

    def insert(self, device) -> int:
        now = datetime.now().isoformat()
        availability = device.availability_status or "Unknown"
        last_available = now if availability == "Online" else None
        cursor = self.connection.execute(
            "INSERT INTO devices(ip_address, ipv6_address, mac_address, hostname, "
            "manufacturer, device_type, classification_confidence, custom_name, "
            "trusted, trust_status, availability_status, first_seen, last_seen, "
            "last_available, last_status_change, discovery_source, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                device.ip_address,
                device.ipv6_address,
                device.mac_address,
                device.hostname,
                device.manufacturer,
                device.device_type,
                device.classification_confidence,
                device.custom_name,
                1 if device.trust_status == "Trusted" else 0,
                device.trust_status or "Unknown",
                availability,
                now,
                now,
                last_available,
                now,
                device.discovery_source,
                device.notes or "",
            ),
        )
        self.connection.commit()
        return int(cursor.lastrowid)

    def update_discovery(self, device_id: int, ip_address: str, mac_address: Optional[str],
                         hostname: Optional[str], classification: dict, discovery_source: str) -> None:
        now = datetime.now().isoformat()
        self.connection.execute(
            "UPDATE devices SET ip_address=?, mac_address=COALESCE(?, mac_address), "
            "hostname=COALESCE(?, hostname), device_type=?, "
            "classification_confidence=?, last_seen=?, discovery_source=?, "
            "availability_status='Online', last_available=?, "
            "last_status_change=CASE WHEN availability_status != 'Online' "
            "THEN ? ELSE last_status_change END "
            "WHERE id=?",
            (
                ip_address,
                mac_address,
                hostname,
                classification["category"],
                classification["confidence"],
                now,
                discovery_source,
                now,
                now,
                device_id,
            ),
        )
        self.connection.commit()

    def update_user_fields(self, device_id: int, custom_name: Optional[str],
                           trust_status: Optional[str], notes: Optional[str],
                           device_type: Optional[str] = None) -> None:
        fields = []
        values = []
        if custom_name is not None:
            fields.append("custom_name=?")
            values.append(custom_name)
        if trust_status is not None:
            fields.append("trust_status=?")
            values.append(trust_status)
            fields.append("trusted=?")
            values.append(1 if trust_status == "Trusted" else 0)
        if notes is not None:
            fields.append("notes=?")
            values.append(notes)
        if device_type is not None:
            fields.append("device_type=?")
            values.append(device_type)
        if not fields:
            return
        values.append(device_id)
        self.connection.execute(
            f"UPDATE devices SET {', '.join(fields)} WHERE id=?",
            tuple(values),
        )
        self.connection.commit()

    def set_availability(self, device_id: int, status: str) -> None:
        now = datetime.now().isoformat()
        self.connection.execute(
            "UPDATE devices SET availability_status=?, last_status_change=?, "
            "last_available=CASE WHEN ?='Online' THEN ? ELSE last_available END "
            "WHERE id=?",
            (status, now, status, now, device_id),
        )
        self.connection.commit()

    def get_by_id(self, device_id: int):
        return self.connection.execute(
            "SELECT * FROM devices WHERE id=?",
            (device_id,),
        ).fetchone()

    def get_details(self, device_id: int) -> Optional[dict]:
        row = self.get_by_id(device_id)
        if row is None:
            return None
        device = dict(row)
        device["ports"] = [
            dict(item)
            for item in self.connection.execute(
                "SELECT p.*, s.start_time AS scan_start_time FROM ports p "
                "LEFT JOIN scans s ON s.id=p.scan_id "
                "WHERE p.device_id=? OR p.target_ip=? "
                "ORDER BY p.last_checked DESC LIMIT 50",
                (device_id, device["ip_address"]),
            ).fetchall()
        ]
        device["events"] = [
            dict(item)
            for item in self.connection.execute(
                "SELECT * FROM device_events WHERE device_id=? "
                "ORDER BY created_at DESC LIMIT 20",
                (device_id,),
            ).fetchall()
        ]
        device["monitoring"] = [
            dict(item)
            for item in self.connection.execute(
                "SELECT * FROM device_monitoring WHERE device_id=? "
                "ORDER BY checked_at DESC LIMIT 10",
                (device_id,),
            ).fetchall()
        ]
        return device

    def delete(self, device_id: int) -> None:
        self.connection.execute("DELETE FROM device_events WHERE device_id=?", (device_id,))
        self.connection.execute("DELETE FROM device_monitoring WHERE device_id=?", (device_id,))
        self.connection.execute("UPDATE ports SET device_id=NULL WHERE device_id=?", (device_id,))
        self.connection.execute("DELETE FROM devices WHERE id=?", (device_id,))
        self.connection.commit()

    def record_monitoring(self, device_id: int, check_status: str, response_time=None,
                          check_method: str = "TCP connect") -> None:
        from datetime import datetime
        self.connection.execute(
            "INSERT INTO device_monitoring(device_id, check_method, check_status, "
            "response_time, checked_at) VALUES (?, ?, ?, ?, ?)",
            (device_id, check_method, check_status, response_time, datetime.now().isoformat()),
        )
        self.connection.commit()
