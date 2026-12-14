from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class NetworkInfo:
    connected: bool = False
    connection_type: str = "Unknown"
    interface_name: Optional[str] = None
    local_ip: Optional[str] = None
    subnet_mask: Optional[str] = None
    cidr: Optional[str] = None
    broadcast: Optional[str] = None
    gateway: Optional[str] = None
    gateway_mac: Optional[str] = None
    dns_servers: List[str] = field(default_factory=list)
    ssid: Optional[str] = None
    bssid: Optional[str] = None
    signal_strength: Optional[int] = None
    signal_strength_unit: Optional[str] = None
    frequency: Optional[int] = None
    security_type: Optional[str] = None
    wifi_evidence_source: Optional[str] = None
    wifi_capabilities: Optional[str] = None
    collected_at: datetime = field(default_factory=datetime.now)
