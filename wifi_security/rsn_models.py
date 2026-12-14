from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class RSNParseResult:
    element_id: int
    length: int
    version: int
    group_cipher: str
    pairwise_ciphers: List[str] = field(default_factory=list)
    akm_suites: List[str] = field(default_factory=list)
    mfpc: Optional[bool] = None
    mfpr: Optional[bool] = None
    pmkid_count: Optional[int] = None
    group_mgmt_cipher: Optional[str] = None
    evidence: str = "RSN Information Element"
