from wifi_security.assessment_engine import assess_wifi


def run_wifi_security_assessment(info) -> object:
    evidence = getattr(info, "wifi_capabilities", None) or getattr(info, "security_type", None) or ""
    source = getattr(info, "wifi_evidence_source", None) or "Insufficient evidence"
    return assess_wifi(
        ssid=getattr(info, "ssid", None),
        bssid=getattr(info, "bssid", None),
        security_evidence=evidence,
        evidence_source=source if evidence else "Insufficient evidence",
    )
