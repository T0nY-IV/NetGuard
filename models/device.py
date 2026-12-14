from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Device:
    internal_id: Optional[int] = None
    ip_address: str = ""
    ipv6_address: Optional[str] = None
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    manufacturer: Optional[str] = None
    device_type: str = "Unknown"
    classification_confidence: str = "Low"
    custom_name: Optional[str] = None
    trust_status: str = "Unknown"
    availability_status: str = "Unknown"
    first_seen: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)
    last_available: Optional[datetime] = None
    last_status_change: Optional[datetime] = None
    discovery_source: str = "TCP discovery"
    notes: str = ""
