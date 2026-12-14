from dataclasses import dataclass


@dataclass
class WifiFinding:
    title: str
    description: str
    severity: str
    confidence: str
    evidence: str
    recommendation: str
