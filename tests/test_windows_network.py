from platforms.windows_network import WindowsNetworkProvider


def test_gateway_mac_parser(monkeypatch):
    provider = WindowsNetworkProvider()

    class Result:
        stdout = " 192.168.1.1  aa-bb-cc-dd-ee-ff  dynamic"

    monkeypatch.setattr(
        "platforms.windows_network.subprocess.run",
        lambda *args, **kwargs: Result(),
    )
    assert provider._gateway_mac("192.168.1.1") == "AA:BB:CC:DD:EE:FF"


def test_windows_wifi_parser_missing_output(monkeypatch):
    provider = WindowsNetworkProvider()

    class Result:
        stdout = ""

    monkeypatch.setattr(
        "platforms.windows_network.subprocess.run",
        lambda *args, **kwargs: Result(),
    )
    assert provider._get_windows_wifi() == {}


def test_interface_selection_handles_disconnected_adapters():
    provider = WindowsNetworkProvider()
    selected = provider._gateway_mac(None)
    assert selected is None
