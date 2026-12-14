def identify_security_protocol(evidence: str = "", capabilities: str = "") -> tuple:
    combined = f"{evidence} {capabilities}".upper()
    if "OWE" in combined:
        return "WPA3 Enhanced Open", "ScanResult or API evidence"
    if "WPA3" in combined or "SAE" in combined:
        return "WPA3 Personal", "ScanResult or API evidence"
    if "SUITE-B" in combined or "WPA3-ENTERPRISE" in combined:
        return "WPA3 Enterprise", "ScanResult or API evidence"
    if "WPA2" in combined and "WPA" in combined:
        if "EAP" in combined:
            return "WPA/WPA2 Enterprise", "ScanResult or API evidence"
        return "WPA/WPA2", "ScanResult or API evidence"
    if "WPA2" in combined or "RSN" in combined:
        if "EAP" in combined:
            return "WPA2 Enterprise", "ScanResult or API evidence"
        return "WPA2 Personal", "ScanResult or API evidence"
    if "WPA" in combined:
        if "EAP" in combined:
            return "WPA Enterprise", "ScanResult or API evidence"
        return "WPA Personal", "ScanResult or API evidence"
    if "WEP" in combined:
        return "WEP", "ScanResult or API evidence"
    if "OPEN" in combined or not combined.strip():
        return ("Open" if "OPEN" in combined else "Unknown", "Available network information")
    return "Unknown", "Available network information"
