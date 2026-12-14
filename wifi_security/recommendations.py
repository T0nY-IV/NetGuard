def get_wifi_recommendations(protocol: str, pmf_status: str) -> list:
    recommendations = []
    if protocol == "Open":
        recommendations.append("Use WPA2-AES or WPA3 security rather than leaving the network open.")
    if protocol == "WEP":
        recommendations.append("WEP is obsolete. Replace it with a modern Wi-Fi security configuration.")
    if protocol in ("WPA Personal", "WPA/WPA2", "WPA/WPA2 Legacy"):
        recommendations.append("Migrate to WPA2-AES or WPA3 after verifying device compatibility.")
    if "WPA2" in protocol:
        recommendations.append("Use AES/CCMP and consider WPA3 migration where supported.")
    if "WPA3" in protocol:
        recommendations.append("Continue using WPA3 and verify PMF is compatible with required clients.")
    if pmf_status == "PMF Disabled":
        recommendations.append("Enable Protected Management Frames if supported by the access point and clients.")
    elif pmf_status == "PMF Optional":
        recommendations.append("Consider requiring PMF after verifying client compatibility.")
    elif pmf_status == "PMF Required":
        recommendations.append("PMF is advertised as required. Continue monitoring configuration and client compatibility.")
    elif pmf_status == "Insufficient Information":
        recommendations.append("Record access-point PMF configuration or obtain supported RSN evidence.")
    return recommendations or ["Review the access-point configuration and retain evidence for a manual assessment."]
