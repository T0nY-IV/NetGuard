from device_manager.device_classifier import classify_device


def test_known_hostname_classification():
    assert classify_device("living-room-camera")["category"] == "Camera"
    assert classify_device("office-printer")["category"] == "Printer"
    assert classify_device("iphone-john")["category"] == "Smartphone"


def test_unknown_hostname_has_low_confidence():
    result = classify_device(None, [], None)
    assert result["category"] == "Unknown"
    assert result["confidence"] == "Low"
