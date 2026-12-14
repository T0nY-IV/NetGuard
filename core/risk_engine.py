from models.finding import Finding
from core.risk_rules import evaluate_finding


def evaluate_and_create_finding(
    title: str,
    description: str,
    evidence: str,
    recommendation: str,
    affected_target: str,
    source_module: str,
    category: str = "Other",
    confidence: str = "Low",
) -> Finding:
    severity, rule_confidence, rule_category = evaluate_finding(title, evidence, category)
    if confidence == "Low" and rule_confidence != "Low":
        confidence = rule_confidence
    return Finding(
        title=title,
        description=description,
        category=rule_category,
        severity=severity,
        confidence=confidence,
        affected_target=affected_target,
        source_module=source_module,
        evidence=evidence,
        recommendation=recommendation,
        status="New",
    )


def deduplicate_findings(findings: list) -> list:
    unique = {}
    for finding in findings:
        key = (
            finding.title.strip().lower(),
            finding.affected_target.strip().lower(),
            finding.category.lower(),
        )
        existing = unique.get(key)
        if existing is None:
            unique[key] = finding
        else:
            existing.last_observed_timestamp = finding.last_observed_timestamp
    return list(unique.values())


def findings_from_ports(target: str, port_results: list) -> list:
    findings = []
    exposed = {
        21: ("FTP service exposed", "FTP exposure", "Medium"),
        23: ("Telnet service exposed", "Telnet exposure", "High"),
        445: ("SMB service exposed", "SMB exposure", "Medium"),
        3306: ("MySQL service exposed", "Database service exposure", "High"),
        5432: ("PostgreSQL service exposed", "Database service exposure", "High"),
        3389: ("Remote Desktop service exposed", "Remote access exposure", "High"),
    }
    for port in port_results:
        if port.state != "Open":
            continue
        observation = exposed.get(port.port_number)
        if observation:
            title, evidence, severity = observation
            findings.append(Finding(
                title=title,
                description=f"{port.service_name} was reachable on TCP port {port.port_number}.",
                severity=severity,
                confidence="Medium",
                evidence=evidence,
                recommendation="Restrict the service to authorized networks and verify that strong authentication is required.",
                affected_target=f"{target}:{port.port_number}",
            ))
    return findings
