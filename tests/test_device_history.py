import tempfile

from database.db import connect_database
from device_manager.device_history import DeviceHistory
from device_manager.device_repository import DeviceRepository
from models.device import Device


def test_device_history_records_trust_change():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    connection = connect_database(file.name)
    repository = DeviceRepository(connection)
    device_id = repository.insert(Device(ip_address="192.168.1.10"))
    history = DeviceHistory(connection)
    history.record(device_id, "Device trust changed", "Marked trusted", "Unknown", "Trusted")
    rows = history.get_for_device(device_id)
    assert rows[0]["event_type"] == "Device trust changed"
