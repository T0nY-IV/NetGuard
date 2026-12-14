import re
from typing import List, Optional


def classify_device(hostname: Optional[str], open_ports: List[int] = None, manufacturer: Optional[str] = None) -> dict:
    hostname = (hostname or "").lower()
    open_ports = open_ports or []
    evidence = []

    if re.search(r"(router|gateway|ap-|access-point)", hostname):
        evidence.append("hostname suggests network infrastructure")
        return {"category": "Router", "confidence": "Medium", "evidence": "; ".join(evidence)}
    if re.search(r"(printer|print|epson|hp-|canon)", hostname):
        evidence.append("hostname suggests a printer")
        return {"category": "Printer", "confidence": "Medium", "evidence": "; ".join(evidence)}
    if re.search(r"(camera|cam-|ipc)", hostname):
        evidence.append("hostname suggests a camera")
        return {"category": "Camera", "confidence": "Medium", "evidence": "; ".join(evidence)}
    if re.search(r"(nas|storage|synology|qnap)", hostname):
        evidence.append("hostname suggests network storage")
        return {"category": "Network storage", "confidence": "Medium", "evidence": "; ".join(evidence)}
    if re.search(r"(iphone|ipad|android|phone)", hostname):
        evidence.append("hostname suggests a mobile device")
        return {"category": "Smartphone", "confidence": "Medium", "evidence": "; ".join(evidence)}
    if re.search(r"(desktop|pc-|laptop|notebook)", hostname):
        evidence.append("hostname suggests a computer")
        category = "Laptop" if "laptop" in hostname or "notebook" in hostname else "Desktop"
        return {"category": category, "confidence": "Medium", "evidence": "; ".join(evidence)}
    if 22 in open_ports or 3389 in open_ports:
        evidence.append("remote-access service was detected")
        return {"category": "Server", "confidence": "Low", "evidence": "; ".join(evidence)}
    if manufacturer:
        evidence.append("manufacturer information was available")
        return {"category": "Unknown", "confidence": "Low", "evidence": "; ".join(evidence)}
    return {
        "category": "Unknown",
        "confidence": "Low",
        "evidence": "No reliable classification evidence",
    }
