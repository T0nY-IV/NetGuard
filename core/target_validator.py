import ipaddress
import re
from typing import Iterable, List


DOMAIN_RE = re.compile(
    r"^(?=.{1,253}\.?$)(?!-)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}\.?$"
)
MAX_AUTOMATIC_SUBNET_HOSTS = 1024


def validate_ip(value: str) -> str:
    try:
        return str(ipaddress.ip_address(value.strip()))
    except (ipaddress.AddressValueError, ValueError):
        raise ValueError("Enter a valid IPv4 or IPv6 address.")


def validate_ipv4(value: str) -> str:
    try:
        address = ipaddress.IPv4Address(value.strip())
        if address.is_unspecified:
            raise ValueError
        return str(address)
    except (ipaddress.AddressValueError, ValueError):
        raise ValueError("Enter a valid IPv4 address.")


def validate_domain(value: str) -> str:
    domain = value.strip().rstrip(".")
    if not DOMAIN_RE.match(domain):
        raise ValueError("Enter a valid domain name.")
    return domain


def validate_target(value: str) -> tuple:
    text = value.strip()
    if not text:
        raise ValueError("Target is required.")
    try:
        return ("ip", validate_ip(text))
    except ValueError:
        if DOMAIN_RE.match(text.rstrip(".")):
            return ("domain", validate_domain(text))
        raise ValueError("Enter a valid IPv4, IPv6 address, or domain name.")


def validate_ports(value: str | Iterable[int]) -> List[int]:
    if isinstance(value, str):
        parts = [item.strip() for item in value.split(",") if item.strip()]
        if not parts:
            raise ValueError("At least one port is required.")
        raw_ports = parts
    else:
        raw_ports = list(value)

    ports = []
    for raw in raw_ports:
        try:
            port = int(raw)
        except (TypeError, ValueError):
            raise ValueError("Ports must be integers.")
        if port < 1 or port > 65535:
            raise ValueError("Ports must be between 1 and 65535.")
        if port not in ports:
            ports.append(port)
    if len(ports) > 256:
        raise ValueError("A maximum of 256 ports may be scanned at once.")
    return ports


def validate_cidr(value: str, require_confirmation: bool = False) -> ipaddress.IPv4Network:
    try:
        network = ipaddress.IPv4Network(value.strip(), strict=False)
    except (ipaddress.AddressValueError, ipaddress.NetmaskValueError, ValueError):
        raise ValueError("The detected local network has an invalid CIDR.")
    hosts = network.num_addresses - 2
    if hosts > MAX_AUTOMATIC_SUBNET_HOSTS and not require_confirmation:
        raise ValueError(
            f"The subnet contains {hosts} hosts. Confirm the large-range scan before continuing."
        )
    if hosts > 4096:
        raise ValueError("Local subnet exceeds the safe limit of 4096 hosts.")
    return network
