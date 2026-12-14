from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class DeviceEvent:
    event_id: Optional[int] = None
    device_id: int = 0
    event_type: str = ""
    description: str = ""
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    created_at: datetime = None
