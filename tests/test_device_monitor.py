from types import SimpleNamespace
import tempfile

from database.db import connect_database
from device_manager.device_repository import DeviceRepository
from device_manager.device_monitor import DeviceMonitor
from device_manager.device_inventory import DeviceInventory


def test_monitor_requires_multiple_failures(monkeypatch):
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    connection = connect_database(file.name)
    inventory = DeviceInventory(connection)
    discovered = SimpleNamespace(ip_address="127.0.0.1", mac_address=None,
                                 hostname=None, discovery_method="TCP")
    device_id = inventory.upsert_discovered([discovered])["new"][0]

    monkeypatch.setattr(
        "device_manager.device_monitor.check_tcp_port",
        lambda *args, **kwargs: SimpleNamespace(state="Closed", response_time_ms=10),
    )
    monitor = DeviceMonitor(connection, failure_threshold=2)
    device = inventory.repository.get_by_id(device_id)
    assert monitor.check_device(dict(device)) == "Unknown"
    assert monitor.check_device(dict(device)) == "Offline"


def test_monitor_cancel_is_supported():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    connection = connect_database(file.name)
    monitor = DeviceMonitor(connection)
    monitor.stop()
    assert monitor.cancel_event.is_set()
