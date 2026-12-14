from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class DeviceMonitoringResult:
    device_id: int
    check_method: str
    check_status: str
    response_time: Optional[float]
    checked_at: datetime
