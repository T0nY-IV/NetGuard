from models.wifi_assessment import WifiAssessment
from wifi_security.pmf_analyzer import analyze_pmf
from wifi_security.recommendations import get_wifi_recommendations
from wifi_security.security_protocol import identify_security_protocol


def assess_wifi(
    ssid=None,
    bssid=None,
    security_evidence="",
    mfpc=None,
    mfpr=None,
    evidence_source="Insufficient evidence",
    authentication_suites=None,
    pairwise_ciphers=None,
    group_cipher=None,
) -> WifiAssessment:
    protocol, source = identify_security_protocol(security_evidence)
    pmf = analyze_pmf(mfpc, mfpr, evidence_source)
    recommendations = get_wifi_recommendations(protocol, pmf.status)
    if evidence_source != "Insufficient evidence":
        confidence = pmf.confidence
    else:
        confidence = "Low"
    return WifiAssessment(
        ssid=ssid,
        bssid=bssid,
        security_protocol=protocol,
        authentication_suites=authentication_suites or [],
        pairwise_ciphers=pairwise_ciphers or [],
        group_cipher=group_cipher,
        mfpc=pmf.mfpc,
        mfpr=pmf.mfpr,
        pmf_status=pmf.status,
        evidence_source=evidence_source,
        confidence=confidence,
        recommendations=recommendations,
    )
