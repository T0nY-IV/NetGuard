import ipaddress
import sys
from types import SimpleNamespace

from core.network_info import (
    cidr_for,
    is_valid_gateway,
    normalize_ipv4,
    select_primary_interface,
    subnet_details,
)
from core.network_models import NetworkInfo


def test_normalize_ipv4():
    assert normalize_ipv4("192.168.1.42") == "192.168.1.42"
    assert normalize_ipv4("999.1.1.1") is None
    assert normalize_ipv4("fe80::1") is None


def test_cidr_and_subnet_calculation():
    assert cidr_for("192.168.1.42", "255.255.255.0") == "192.168.1.0/24"
    prefix, broadcast = subnet_details("192.168.1.42", "255.255.255.0")
    assert prefix == "24"
    assert broadcast == "192.168.1.255"
    assert ipaddress.IPv4Network(cidr_for("10.0.0.8", "255.255.0.0"), strict=False).prefixlen == 16


def test_valid_gateway():
    assert is_valid_gateway("192.168.1.1")
    assert not is_valid_gateway("not-an-ip")


def test_primary_interface_prefers_real_adapter_over_virtual():
    interfaces = [
        {
            "description": "VirtualBox Host-Only Ethernet Adapter",
            "local_ip": "192.168.56.1",
            "gateway": "192.168.56.254",
            "ip_enabled": True,
        },
        {
            "description": "Intel Ethernet Adapter",
            "local_ip": "10.0.0.42",
            "gateway": "10.0.0.1",
            "ip_enabled": True,
        },
        {
            "description": "Disconnected Wi-Fi",
            "local_ip": None,
            "gateway": None,
            "ip_enabled": False,
        },
    ]
    selected = select_primary_interface(interfaces)
    assert selected["description"] == "Intel Ethernet Adapter"


def test_empty_network_info_for_missing_data():
    info = NetworkInfo()
    assert info.connected is False
    assert info.connection_type == "Unknown"
    assert info.dns_servers == []
    assert info.ssid is None


def test_android_wifi_permission_denial_preserves_network_details(monkeypatch):
    from platforms.android_network import AndroidNetworkProvider

    class Address:
        def __init__(self, value):
            self.value = value

        def getHostAddress(self):
            return self.value

    class LinkAddress:
        def getAddress(self):
            return Address("192.168.1.15")

        def getPrefixLength(self):
            return 24

    class Route:
        def __init__(self, gateway, is_default):
            self.gateway = gateway
            self.default = is_default

        def isDefaultRoute(self):
            return self.default

        def getGateway(self):
            return Address(self.gateway)

    class LinkProperties:
        def getInterfaceName(self):
            return "wlan0"

        def getLinkAddresses(self):
            return [LinkAddress()]

        def getRoutes(self):
            return [Route("0.0.0.0", False), Route("192.168.1.1", True)]

        def getDnsServers(self):
            return [Address("8.8.8.8")]

    class Capabilities:
        def hasTransport(self, transport):
            return transport == 1

    class Connectivity:
        def getActiveNetwork(self):
            return object()

        def getNetworkCapabilities(self, _network):
            return Capabilities()

        def getLinkProperties(self, _network):
            return LinkProperties()

    class WifiManager:
        def getConnectionInfo(self):
            raise PermissionError("Wi-Fi details require a runtime permission")

    connectivity = Connectivity()
    wifi_manager = WifiManager()

    class Activity:
        def getSystemService(self, service):
            return connectivity if service == "connectivity" else wifi_manager

    class Context:
        CONNECTIVITY_SERVICE = "connectivity"
        WIFI_SERVICE = "wifi"

    class NetworkCapabilities:
        TRANSPORT_WIFI = 1
        TRANSPORT_ETHERNET = 2
        TRANSPORT_CELLULAR = 3

    classes = {
        "org.kivy.android.PythonActivity": SimpleNamespace(mActivity=Activity()),
        "android.content.Context": Context,
        "android.net.NetworkCapabilities": NetworkCapabilities,
    }
    monkeypatch.setitem(
        sys.modules,
        "jnius",
        SimpleNamespace(autoclass=lambda name: classes[name]),
    )

    info = AndroidNetworkProvider().collect()

    assert info.connected is True
    assert info.connection_type == "Wi-Fi"
    assert info.interface_name == "wlan0"
    assert info.local_ip == "192.168.1.15"
    assert info.gateway == "192.168.1.1"
    assert info.dns_servers == ["8.8.8.8"]
    assert info.ssid is None


def test_android_provider_selected_in_python_for_android_environment(monkeypatch):
    from platforms import platform_factory
    from platforms.android_network import AndroidNetworkProvider

    monkeypatch.setattr(platform_factory.sys, "platform", "linux")
    monkeypatch.setenv("ANDROID_ARGUMENT", "/data/user/0/org.netguard.netguard/files/app")

    assert isinstance(platform_factory.get_network_provider(), AndroidNetworkProvider)
