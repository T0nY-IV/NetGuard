import ipaddress
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from threading import Event
from typing import Callable, Optional

from core.target_validator import validate_cidr
from scanners.scan_models import DeviceResult


DISCOVERY_PORTS = (22, 80, 443, 445, 3389, 8080)


def get_hostname(ip_address: str) -> Optional[str]:
    try:
        return socket.gethostbyaddr(ip_address)[0]
    except (socket.herror, socket.gaierror, OSError):
        return None


def get_windows_arp_table() -> dict:
    if not __import__("sys").platform.startswith("win"):
        return {}
    try:
        result = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return {}
    import re
    entries = {}
    for line in result.stdout.splitlines():
        match = re.search(
            r"(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-fA-F]{2}(?:[-:][0-9a-fA-F]{2}){5})",
            line,
        )
        if match:
            entries[match.group(1)] = match.group(2).replace("-", ":").upper()
    return entries


def probe_host(ip_address: str, timeout: float = 0.45, ports=DISCOVERY_PORTS) -> Optional[DeviceResult]:
    for port in ports:
        try:
            with socket.create_connection((ip_address, port), timeout=timeout):
                return DeviceResult(
                    ip_address=ip_address,
                    response_status="Responsive",
                    discovery_method="TCP connect",
                    discovered_at=datetime.now(),
                )
        except (TimeoutError, ConnectionRefusedError, socket.timeout, OSError):
            continue
    return None


def discover_devices(
    cidr: str,
    timeout: float = 0.45,
    max_workers: int = 32,
    require_large_confirmation: bool = False,
    cancel_event: Event | None = None,
    progress_callback: Callable | None = None,
) -> list:
    network = validate_cidr(cidr, require_confirmation=require_large_confirmation)
    if network.version != 4:
        raise ValueError("Local discovery currently supports IPv4 networks.")

    if cancel_event is None:
        cancel_event = Event()
    addresses = [str(address) for address in network.hosts()]
    arp_table = get_windows_arp_table()
    executor = ThreadPoolExecutor(
        max_workers=max(1, min(max_workers, 64)),
        thread_name_prefix="netguard-discovery",
    )
    futures = {
        executor.submit(probe_host, address, timeout): address
        for address in addresses
        if not cancel_event.is_set()
    }

    devices = []
    processed = 0
    try:
        for future in as_completed(futures):
            if cancel_event.is_set():
                break
            address = futures[future]
            try:
                device = future.result()
            except Exception:
                device = None
            if device:
                device.hostname = get_hostname(address)
                device.mac_address = arp_table.get(address)
                devices.append(device)
            processed += 1
            if progress_callback:
                progress_callback({
                    "stage": "Discovering local devices",
                    "hosts_processed": processed,
                    "hosts_total": len(futures),
                    "devices_found": len(devices),
                })
    finally:
        executor.shutdown(wait=True, cancel_futures=True)
    return sorted(devices, key=lambda item: ipaddress.IPv4Address(item.ip_address))
