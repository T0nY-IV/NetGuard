from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class LabAssessment:
    access_point_model: str = ""
    manufacturer: str = ""
    firmware_version: str = ""
    security_mode: str = ""
    configured_pmf: str = "Unknown"
    client_device: str = ""
    android_version: str = ""
    expected_behavior: str = ""
    observed_behavior: str = ""
    router_logs: str = ""
    test_result: str = "Manual review required"
    notes: str = ""
    created_at: datetime = None


def validate_lab_assessment(
    configured_pmf: str,
    expected_behavior: str,
    observed_behavior: str,
    router_logs: str = "",
) -> tuple:
    valid_configurations = {"Disabled", "Optional", "Required", "Unknown"}
    if configured_pmf not in valid_configurations:
        raise ValueError("Configured PMF must be Disabled, Optional, Required, or Unknown.")
    if not expected_behavior.strip():
        raise ValueError("Expected PMF behavior is required.")
    if not observed_behavior.strip():
        raise ValueError("Observed client behavior is required.")
    if configured_pmf == "Unknown" or not router_logs.strip():
        return "Insufficient evidence"
    expected = expected_behavior.lower()
    observed = observed_behavior.lower()
    if "match" in observed or expected == observed:
        return "Configuration matches expected behavior"
    if "mismatch" in observed or "issue" in observed:
        return "Configuration mismatch"
    if "compatibility" in observed or "client" in observed:
        return "Client compatibility issue"
    return "Manual review required"
