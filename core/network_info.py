import ipaddress
from typing import Iterable, Optional, Tuple


def normalize_ipv4(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    try:
        address = ipaddress.IPv4Address(str(value).strip())
        return str(address)
    except (ipaddress.AddressValueError, ValueError):
        return None


def subnet_details(ip_address: str, subnet_mask: str) -> Tuple[str, str]:
    network = ipaddress.IPv4Network(f"{ip_address}/{subnet_mask}", strict=False)
    return f"{network.prefixlen}", str(network.broadcast_address)


def cidr_for(ip_address: str, subnet_mask: str) -> str:
    network = ipaddress.IPv4Network(f"{ip_address}/{subnet_mask}", strict=False)
    return str(network)


def is_valid_gateway(value: Optional[str]) -> bool:
    return normalize_ipv4(value) is not None


def select_primary_interface(
    interfaces: Iterable[dict],
) -> Optional[dict]:
    candidates = [
        item for item in interfaces
        if item.get("local_ip")
        and item.get("gateway")
        and item.get("ip_enabled", True)
    ]
    if not candidates:
        return None

    def score(item: dict) -> tuple:
        description = str(item.get("description") or "").lower()
        type_score = 0
        if "wi-fi" in description or "wireless" in description:
            type_score = 3
        elif "ethernet" in description:
            type_score = 2
        if any(name in description for name in ("virtual", "vbox", "hyper-v", "vpn", "wsl", "loopback")):
            type_score -= 10
        return (type_score, item.get("has_gateway", False))

    return max(candidates, key=score)
