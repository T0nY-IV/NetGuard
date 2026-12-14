def format_wifi_signal(signal_strength, unit=None) -> str:
    if signal_strength is None:
        return "Not available"
    return f"{signal_strength}{unit or ''}"
