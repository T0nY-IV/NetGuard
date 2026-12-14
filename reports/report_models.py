from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class ReportMetadata:
    report_id: Optional[int] = None
    report_type: str = ""
    report_title: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    file_name: str = ""
    file_path: str = ""
    related_scan_id: Optional[int] = None
    status: str = "Generated"
    file_size: int = 0
