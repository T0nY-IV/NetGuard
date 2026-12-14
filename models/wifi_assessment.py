from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class WifiAssessment:
    ssid: Optional[str]
    bssid: Optional[str]
    security_protocol: str
    authentication_suites: List[str] = field(default_factory=list)
    pairwise_ciphers: List[str] = field(default_factory=list)
    group_cipher: Optional[str] = None
    mfpc: Optional[bool] = None
    mfpr: Optional[bool] = None
    pmf_status: str = "Insufficient Information"
    evidence_source: str = "Insufficient evidence"
    confidence: str = "Low"
    negotiated_pmf: Optional[bool] = None
    recommendations: List[str] = field(default_factory=list)
    assessed_at: datetime = field(default_factory=datetime.now)
