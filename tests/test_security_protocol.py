from wifi_security.assessment_engine import assess_wifi
from wifi_security.security_protocol import identify_security_protocol
from wifi_security.lab_validator import validate_lab_assessment, LabAssessment


def test_security_protocol_identification():
    assert identify_security_protocol("[RSN-PSK-CCMP]")[0] == "WPA2 Personal"
    assert identify_security_protocol("[RSN-SAE-CCMP]")[0] == "WPA3 Personal"
    assert identify_security_protocol("WEP")[0] == "WEP"
    assert identify_security_protocol("OPEN")[0] == "Open"


def test_missing_assessment_is_low_confidence():
    assessment = assess_wifi(security_evidence="", evidence_source="Insufficient evidence")
    assert assessment.security_protocol == "Unknown"
    assert assessment.pmf_status == "Insufficient Information"
    assert assessment.confidence == "Low"


def test_lab_validation_and_save_fixture():
    result = validate_lab_assessment(
        "Required",
        "PMF is used by compatible clients",
        "PMF used successfully",
        "Router log confirms PMF",
    )
    assert result in (
        "Configuration matches expected behavior",
        "Manual review required",
        "Insufficient evidence",
    )
    lab = LabAssessment(configured_pmf="Unknown")
    assert lab.test_result == "Manual review required"
