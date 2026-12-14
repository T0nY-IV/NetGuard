from dataclasses import dataclass


@dataclass
class RiskSummary:
    overall_score: float
    overall_level: str
    critical: int
    high: int
    medium: int
    low: int
    informational: int
