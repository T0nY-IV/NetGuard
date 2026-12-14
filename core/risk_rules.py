SEVERITY_WEIGHTS = {
    "Informational": 0,
    "Low": 1,
    "Medium": 2,
    "High": 3,
    "Critical": 4,
}

CONFIDENCE_WEIGHTS = {
    "Low": 0.4,
    "Medium": 0.7,
    "High": 1.0,
}


def calculate_finding_score(severity: str, confidence: str) -> float:
    score = SEVERITY_WEIGHTS.get(severity, 0) * CONFIDENCE_WEIGHTS.get(confidence, 0.4)
    return round(score, 2)


def evaluate_finding(title: str, evidence: str, category: str = "Other") -> tuple:
    text = f"{title} {evidence}".lower()
    if "expired tls" in text or "certificate expired" in text:
        return "High", "Medium", "TLS/Certificate"
    if "hostname mismatch" in text:
        return "Medium", "High", "TLS/Certificate"
    if "telnet" in text:
        return "High", "Medium", "Open Services"
    if "database" in text or "mysql" in text or "postgresql" in text:
        return "High", "Medium", "Open Services"
    if "ftp" in text:
        return "Low", "Medium", "Open Services"
    if "pmf disabled" in text:
        return "Medium", "High", "Wi-Fi Security"
    if "pmf optional" in text:
        return "Low", "Medium", "Wi-Fi Security"
    if "unknown device" in text or "new device" in text:
        return "Informational", "Medium", "Device Monitoring"
    if "open port" in text or "port" in text:
        return "Informational", "Medium", "Open Services"
    return "Informational", "Low", category if category != "Other" else "Other"
