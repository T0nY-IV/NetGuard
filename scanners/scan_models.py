from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from models.finding import Finding


@dataclass
class DeviceResult:
    ip_address: str
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    response_status: str = "Unknown"
    discovery_method: str = "TCP"
    discovered_at: datetime = field(default_factory=datetime.now)


@dataclass
class PortResult:
    target_ip: str
    port_number: int
    protocol: str = "TCP"
    state: str = "Not tested"
    service_name: str = "Unknown"
    service_confidence: str = "Guess"
    response_time_ms: Optional[float] = None
    checked_at: datetime = field(default_factory=datetime.now)


@dataclass
class ScanResult:
    scan_type: str
    target: str
    status: str = "Running"
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    configuration: str = ""
    devices: List[DeviceResult] = field(default_factory=list)
    ports: List[PortResult] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    resolved_addresses: List[str] = field(default_factory=list)
    progress: dict = field(default_factory=dict)
