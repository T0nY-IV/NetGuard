from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class WifiNetwork:
    ssid: Optional[str]
    bssid: Optional[str]
    security_protocol: str
    frequency: Optional[int] = None
    signal_strength: Optional[int] = None
    first_seen: datetime = None
    last_seen: datetime = None
