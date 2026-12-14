from datetime import datetime
from typing import Iterable, Optional

from device_manager.device_classifier import classify_device
from device_manager.device_repository import DeviceRepository
from device_manager.device_history import DeviceHistory
from device_manager.device_notifications import DeviceNotificationManager


class DeviceInventory:
    def __init__(self, connection):
        self.repository = DeviceRepository(connection)
        self.history = DeviceHistory(connection)
        self.notifications = DeviceNotificationManager()

    def upsert_discovered(self, discovered_devices: Iterable) -> dict:
        new_devices = []
        updated_devices = []
        for discovered in discovered_devices:
            mac_address = getattr(discovered, "mac_address", None)
            ip_address = discovered.ip_address
            existing = self.repository.find_by_mac(mac_address) if mac_address else None
            used_ip_fallback = False
            if existing is None:
                existing = self.repository.find_by_ip(ip_address)
                used_ip_fallback = existing is not None

            classification = classify_device(
                getattr(discovered, "hostname", None),
                [],
                None,
            )
            if existing:
                old = dict(existing)
                device_id = old["id"]
                if (old.get("availability_status") or "Unknown") != "Online":
                    self.history.record(
                        device_id,
                        "Availability changed",
                        "A successful local network discovery confirmed the device is responding.",
                        old.get("availability_status") or "Unknown",
                        "Online",
                    )
                if old.get("ip_address") != ip_address:
                    self.history.record(
                        device_id,
                        "IP address changed",
                        "The device was rediscovered with a different IP address.",
                        old.get("ip_address"),
                        ip_address,
                    )
                if (old.get("hostname") or "") != (getattr(discovered, "hostname", None) or ""):
                    self.history.record(
                        device_id,
                        "Hostname changed",
                        "The discovered hostname changed.",
                        old.get("hostname"),
                        getattr(discovered, "hostname", None),
                    )
                self.repository.update_discovery(
                    device_id,
                    ip_address,
                    mac_address,
                    getattr(discovered, "hostname", None),
                    classification,
                    getattr(discovered, "discovery_method", "TCP discovery"),
                )
                self.history.record(
                    device_id,
                    "Device rediscovered",
                    "The device was observed by a network discovery check.",
                    None,
                    ip_address,
                )
                updated_devices.append(device_id)
            else:
                from models.device import Device
                device = Device(
                    ip_address=ip_address,
                    mac_address=mac_address,
                    hostname=getattr(discovered, "hostname", None),
                    device_type=classification["category"],
                    classification_confidence=classification["confidence"],
                    trust_status="Unknown",
                    availability_status="Online",
                    discovery_source=getattr(discovered, "discovery_method", "TCP discovery"),
                )
                device_id = self.repository.insert(device)
                self.history.record(
                    device_id,
                    "First discovered",
                    "A new unrecognized device was discovered.",
                    None,
                    ip_address,
                )
                new_devices.append(device_id)
                self.notifications.notify_once(
                    f"new-device:{device_id}",
                    "New device discovered",
                    "A device was found that is not yet in the local inventory.",
                )
                try:
                    from models.finding import Finding
                    from database.repositories.finding_repository import FindingRepository
                    FindingRepository(self.repository.connection).upsert_finding(Finding(
                        title="Unknown device discovered",
                        description="A newly discovered device is not yet reviewed by the user.",
                        category="Device Monitoring",
                        severity="Informational",
                        confidence="Medium",
                        affected_target=ip_address,
                        source_module="Device Manager",
                        evidence="Local device discovery",
                        recommendation="Review the device and mark it trusted or unknown.",
                        status="New",
                    ))
                except Exception:
                    pass
        return {"new": new_devices, "updated": updated_devices}

    def set_trust_status(self, device_id: int, status: str, notes: Optional[str] = None) -> None:
        if status not in ("Trusted", "Unknown", "Ignored"):
            raise ValueError("Trust status must be Trusted, Unknown, or Ignored.")
        old = self.repository.get_by_id(device_id)
        previous = old["trust_status"] if old else None
        self.repository.update_user_fields(device_id, None, status, notes)
        self.history.record(
            device_id,
            "Device trust changed",
            f"The device was marked {status}.",
            previous,
            status,
        )

    def rename(self, device_id: int, name: str) -> None:
        old = self.repository.get_by_id(device_id)
        previous = old["custom_name"] if old else None
        self.repository.update_user_fields(device_id, name, None, None)
        self.history.record(
            device_id,
            "Device renamed",
            "The custom device name was changed.",
            previous,
            name,
        )

    def update_notes(self, device_id: int, notes: str) -> None:
        self.repository.update_user_fields(device_id, None, None, notes)
        self.history.record(
            device_id,
            "Device notes updated",
            "The user notes were changed.",
            None,
            notes,
        )
