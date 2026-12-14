from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


VALID_SEVERITIES = ("Informational", "Low", "Medium", "High", "Critical")
VALID_CONFIDENCES = ("Low", "Medium", "High")
VALID_STATUSES = ("New", "Active", "Resolved", "Accepted Risk")


@dataclass
class Finding:
    unique_id: Optional[int] = None
    title: str = ""
    description: str = ""
    category: str = "Other"
    severity: str = "Informational"
    confidence: str = "Low"
    affected_target: str = ""
    source_module: str = "Unknown"
    evidence: str = ""
    recommendation: str = ""
    detection_timestamp: datetime = field(default_factory=datetime.now)
    last_observed_timestamp: datetime = field(default_factory=datetime.now)
    status: str = "New"
