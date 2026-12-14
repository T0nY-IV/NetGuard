import ipaddress
import json
import re
import socket
import subprocess
from datetime import datetime
from typing import Dict, Iterable, Optional

from core.network_info import cidr_for, normalize_ipv4, select_primary_interface, subnet_details
from core.network_models import NetworkInfo


class WindowsNetworkProvider:
    def collect(self) -> NetworkInfo:
        interfaces = self._get_interfaces()
        primary = select_primary_interface(interfaces)
        if not primary:
            return NetworkInfo(connected=False, collected_at=datetime.now())

        local_ip = normalize_ipv4(primary.get("local_ip"))
        subnet_mask = normalize_ipv4(primary.get("subnet_mask"))
        cidr = None
        broadcast = None
        if local_ip and subnet_mask:
            cidr_value, broadcast_value = subnet_details(local_ip, subnet_mask)
            cidr = cidr_for(local_ip, subnet_mask)
            broadcast = broadcast_value
        gateway = normalize_ipv4(primary.get("gateway"))
        dns_servers = primary.get("dns_servers", [])
        if not dns_servers and primary.get("name"):
            dns_servers = self._get_dns_servers(primary["name"])

        wifi = self._get_windows_wifi()
        connection_type = self._classify_interface(primary.get("description"), primary.get("name"), wifi)
        gateway_mac = self._gateway_mac(gateway)

        return NetworkInfo(
            connected=bool(local_ip),
            connection_type=connection_type,
            interface_name=primary.get("name") or primary.get("description"),
            local_ip=local_ip,
            subnet_mask=subnet_mask,
            cidr=cidr,
            broadcast=broadcast,
            gateway=gateway,
            gateway_mac=gateway_mac,
            dns_servers=dns_servers,
            ssid=wifi.get("ssid"),
            bssid=wifi.get("bssid"),
            signal_strength=wifi.get("signal_strength"),
            signal_strength_unit="%" if wifi.get("signal_strength") is not None else None,
            frequency=wifi.get("frequency"),
            security_type=wifi.get("security_type"),
            wifi_evidence_source="Windows netsh Wi-Fi interface",
            wifi_capabilities=wifi.get("security_type"),
            collected_at=datetime.now(),
        )

    def _get_interfaces(self) -> list:
        command = (
            "Get-CimInstance -ClassName Win32_NetworkAdapterConfiguration "
            "-Filter 'IPEnabled = True' | "
            "Select-Object Description,InterfaceIndex,IPAddress,IPSubnet,"
            "DefaultIPGateway,DNSServerSearchOrder,MACAddress | ConvertTo-Json -Compress"
        )
        output = self._run_powershell(command)
        if not output:
            return []
        try:
            data = json.loads(output)
        except json.JSONDecodeError:
            return []
        if isinstance(data, dict):
            data = [data]

        interfaces = []
        for adapter in data:
            ip_addresses = adapter.get("IPAddress") or []
            subnets = adapter.get("IPSubnet") or []
            local_ip = next((normalize_ipv4(item) for item in ip_addresses if normalize_ipv4(item)), None)
            subnet_index = ip_addresses.index(local_ip) if local_ip in ip_addresses else 0
            subnet_mask = normalize_ipv4(subnets[subnet_index]) if subnet_index < len(subnets) else None
            gateways = adapter.get("DefaultIPGateway") or []
            gateway = next((normalize_ipv4(item) for item in gateways if normalize_ipv4(item)), None)
            dns = [
                normalize_ipv4(item)
                for item in (adapter.get("DNSServerSearchOrder") or [])
                if normalize_ipv4(item)
            ]
            interfaces.append({
                "name": str(adapter.get("InterfaceIndex") or adapter.get("Description") or "Unknown"),
                "description": adapter.get("Description"),
                "local_ip": local_ip,
                "subnet_mask": subnet_mask,
                "gateway": gateway,
                "dns_servers": dns,
                "ip_enabled": True,
                "has_gateway": bool(gateway),
            })
        return interfaces

    def _run_powershell(self, command: str) -> str:
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            return result.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    def _get_dns_servers(self, interface_index) -> list:
        command = (
            f"(Get-DnsClientServerAddress -InterfaceIndex {int(interface_index)} "
            "-AddressFamily IPv4 -ErrorAction SilentlyContinue).ServerAddresses "
            "| Select-Object -Unique"
        )
        output = self._run_powershell(command)
        if not output:
            return []
        try:
            data = json.loads(output)
        except json.JSONDecodeError:
            data = [line.strip() for line in output.splitlines() if line.strip()]
        if isinstance(data, str):
            data = [data]
        if not isinstance(data, list):
            data = [data]
        return [
            normalize_ipv4(item)
            for item in data
            if normalize_ipv4(item)
        ]

    def _classify_interface(self, description: Optional[str], name: Optional[str], wifi: dict) -> str:
        text = f"{description or ''} {name or ''}".lower()
        if wifi.get("ssid") or "wi-fi" in text or "wireless" in text or "802.11" in text:
            return "Wi-Fi"
        if "ethernet" in text:
            return "Ethernet"
        if "cellular" in text or "wwan" in text:
            return "Cellular"
        return "Unknown"

    def _get_windows_wifi(self) -> dict:
        try:
            result = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return {}
        output = result.stdout
        if not output:
            return {}

        def field(pattern: str) -> Optional[str]:
            match = re.search(pattern, output, re.IGNORECASE)
            return match.group(1).strip() if match else None

        ssid = field(r"(?:^|\n)\s*SSID\s*:\s*(.+)")
        bssid = field(r"(?:^|\n)\s*BSSID\s*:\s*([0-9a-fA-F:-]+)")
        signal_text = field(r"(?:^|\n)\s*Signal\s*:\s*(\d+)")
        frequency_text = field(r"(?:^|\n)\s*Frequency\s*:\s*(\d+)")
        security = field(r"(?:^|\n)\s*(?:Authentication|Security)\s*:\s*(.+)")
        signal = int(signal_text) if signal_text and signal_text.isdigit() else None
        frequency = int(frequency_text) if frequency_text and frequency_text.isdigit() else None
        return {
            "ssid": ssid if ssid not in (None, "") else None,
            "bssid": bssid,
            "signal_strength": signal,
            "frequency": frequency,
            "security_type": security,
        }

    def _gateway_mac(self, gateway: Optional[str]) -> Optional[str]:
        if not gateway:
            return None
        try:
            result = subprocess.run(["arp", "-a", gateway], capture_output=True, text=True, timeout=4, check=False)
        except (OSError, subprocess.SubprocessError):
            return None
        match = re.search(r"([0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})", result.stdout)
        if not match:
            match = re.search(r"([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})", result.stdout)
        return match.group(1).upper().replace("-", ":") if match else None
