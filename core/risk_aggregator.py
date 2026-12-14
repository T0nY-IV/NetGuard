from core.risk_models import RiskSummary
from core.risk_rules import calculate_finding_score


def aggregate_findings(findings: list) -> RiskSummary:
    counts = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0,
        "Informational": 0,
    }
    score = 0.0
    for finding in findings:
        if hasattr(finding, "severity"):
            severity = finding.severity
            confidence = finding.confidence
        elif isinstance(finding, dict):
            severity = finding.get("severity", "Informational")
            confidence = finding.get("confidence", "Low")
        else:
            continue
        if severity in counts:
            counts[severity] += 1
        score += calculate_finding_score(severity, confidence)

    if counts["Critical"] or score >= 12:
        overall = "Critical"
    elif counts["High"] or score >= 7:
        overall = "High"
    elif counts["Medium"] or score >= 3:
        overall = "Medium"
    elif counts["Low"] or score > 0:
        overall = "Low"
    else:
        overall = "Informational"
    return RiskSummary(
        overall_score=round(score, 2),
        overall_level=overall,
        critical=counts["Critical"],
        high=counts["High"],
        medium=counts["Medium"],
        low=counts["Low"],
        informational=counts["Informational"],
    )
