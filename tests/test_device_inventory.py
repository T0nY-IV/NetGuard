import tempfile
from types import SimpleNamespace

from database.db import connect_database
from device_manager.device_inventory import DeviceInventory


def make_inventory():
    file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    file.close()
    connection = connect_database(file.name)
    return DeviceInventory(connection), connection


def test_add_and_update_device_preserves_metadata():
    inventory, connection = make_inventory()
    discovered = SimpleNamespace(
        ip_address="192.168.1.50",
        mac_address="AA:BB:CC:DD:EE:FF",
        hostname="phone.local",
        discovery_method="TCP connect",
    )
    result = inventory.upsert_discovered([discovered])
    assert len(result["new"]) == 1
    device_id = result["new"][0]
    inventory.rename(device_id, "My Phone")
    inventory.set_trust_status(device_id, "Trusted")

    result = inventory.upsert_discovered([discovered])
    assert len(result["updated"]) == 1
    row = inventory.repository.get_by_id(device_id)
    assert row["custom_name"] == "My Phone"
    assert row["trust_status"] == "Trusted"


def test_mac_address_matches_after_ip_address_change():
    inventory, connection = make_inventory()
    first = SimpleNamespace(ip_address="192.168.1.50", mac_address="AA:BB:CC:DD:EE:FF",
                            hostname="host", discovery_method="TCP")
    first_result = inventory.upsert_discovered([first])
    changed = SimpleNamespace(ip_address="192.168.1.99", mac_address="AA:BB:CC:DD:EE:FF",
                              hostname="host", discovery_method="TCP")
    result = inventory.upsert_discovered([changed])
    assert len(result["new"]) == 0
    row = inventory.repository.get_by_id(first_result["new"][0])
    assert row["ip_address"] == "192.168.1.99"


def test_missing_mac_does_not_merge_different_ip():
    inventory, connection = make_inventory()
    first = SimpleNamespace(ip_address="192.168.1.50", mac_address=None,
                            hostname="unknown", discovery_method="TCP")
    second = SimpleNamespace(ip_address="192.168.1.51", mac_address=None,
                             hostname="unknown", discovery_method="TCP")
    first_result = inventory.upsert_discovered([first])
    second_result = inventory.upsert_discovered([second])
    assert len(first_result["new"]) == 1
    assert len(second_result["new"]) == 1


def test_discovery_marks_responsive_device_online_and_details_include_history():
    inventory, connection = make_inventory()
    discovered = SimpleNamespace(
        ip_address="192.168.1.52",
        mac_address="AA:BB:CC:DD:EE:52",
        hostname="tablet.local",
        discovery_method="TCP connect",
    )
    device_id = inventory.upsert_discovered([discovered])["new"][0]
    inventory.history.record(
        device_id,
        "First discovered",
        "A new device was discovered.",
        None,
        "192.168.1.52",
    )

    details = inventory.repository.get_details(device_id)

    assert details["availability_status"] == "Online"
    assert details["last_available"]
    assert details["events"][0]["event_type"] == "First discovered"
    assert details["ports"] == []
    assert details["monitoring"] == []


def test_rediscovery_records_online_transition():
    inventory, connection = make_inventory()
    discovered = SimpleNamespace(
        ip_address="192.168.1.53",
        mac_address="AA:BB:CC:DD:EE:53",
        hostname="laptop.local",
        discovery_method="TCP connect",
    )
    device_id = inventory.upsert_discovered([discovered])["new"][0]
    inventory.repository.set_availability(device_id, "Offline")

    inventory.upsert_discovered([discovered])
    details = inventory.repository.get_details(device_id)

    assert details["availability_status"] == "Online"
    availability_event = next(
        event for event in details["events"]
        if event["event_type"] == "Availability changed"
    )
    assert availability_event["previous_value"] == "Offline"
    assert availability_event["new_value"] == "Online"
