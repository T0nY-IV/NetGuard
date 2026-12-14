from models.finding import Finding
from core.risk_engine import deduplicate_findings, evaluate_and_create_finding
from core.risk_rules import calculate_finding_score
from core.risk_aggregator import aggregate_findings


def test_telnet_is_high_with_medium_confidence():
    finding = evaluate_and_create_finding(
        "Telnet service exposed",
        "TCP 23 accepted a connection",
        "TCP port 23 was open",
        "Disable Telnet",
        "192.168.1.10:23",
        "Network Scanner",
    )
    assert finding.severity == "High"
    assert finding.category == "Open Services"


def test_open_port_is_observation_not_critical():
    finding = evaluate_and_create_finding(
        "Open port detected",
        "A TCP service is reachable",
        "TCP connection succeeded",
        "Review context",
        "192.168.1.10:443",
        "Port Scanner",
    )
    assert finding.severity == "Informational"
    assert finding.confidence != "High"


def test_pmf_optional_is_low_not_vulnerability():
    finding = evaluate_and_create_finding(
        "PMF optional",
        "PMF is advertised as optional",
        "MFPC=1 MFPR=0",
        "Consider requiring PMF",
        "Test Wi-Fi",
        "Wi-Fi Security",
    )
    assert finding.severity == "Low"


def test_risk_score_and_aggregation_are_transparent():
    assert calculate_finding_score("Critical", "High") == 4.0
    summary = aggregate_findings([
        Finding(severity="Critical", confidence="High"),
        Finding(severity="Low", confidence="Low"),
    ])
    assert summary.overall_level == "Critical"
    assert summary.critical == 1
    assert summary.low == 1


def test_correlated_findings_are_deduplicated():
    first = Finding(title="Open port detected", affected_target="192.168.1.1:80", category="Open Services")
    second = Finding(title="Open port detected", affected_target="192.168.1.1:80", category="Open Services")
    assert len(deduplicate_findings([first, second])) == 1
