from platforms.platform_factory import get_network_provider


def collect_wifi_information() -> dict:
    info = get_network_provider().collect()
    if info.connection_type != "Wi-Fi":
        return {
            "connected": info.connected,
            "ssid": None,
            "bssid": None,
            "frequency": None,
            "signal_strength": None,
            "security_type": None,
            "evidence_source": "Public network APIs",
            "capabilities": None,
        }
    return {
        "connected": info.connected,
        "ssid": info.ssid,
        "bssid": info.bssid,
        "frequency": info.frequency,
        "signal_strength": info.signal_strength,
        "signal_strength_unit": getattr(info, "signal_strength_unit", None),
        "security_type": info.security_type,
        "evidence_source": getattr(info, "wifi_evidence_source", None),
        "capabilities": getattr(info, "wifi_capabilities", None),
    }
