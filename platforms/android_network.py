import logging
from datetime import datetime

from core.network_models import NetworkInfo

logger = logging.getLogger("NetGuard")


class AndroidNetworkProvider:
    def collect(self) -> NetworkInfo:
        try:
            from jnius import autoclass
        except ImportError as exc:
            logger.warning("Android networking APIs unavailable: %s", exc)
            return NetworkInfo(connected=False, collected_at=datetime.now())

        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            activity = PythonActivity.mActivity
            connectivity = activity.getSystemService(Context.CONNECTIVITY_SERVICE)
            network = connectivity.getActiveNetwork()
            if network is None:
                return NetworkInfo(connected=False, collected_at=datetime.now())

            capabilities = connectivity.getNetworkCapabilities(network)
            link_properties = connectivity.getLinkProperties(network)
            connected = capabilities is not None
            connection_type = self._connection_type(capabilities, autoclass)

            local_ip = None
            gateway = None
            dns_servers = []
            interface_name = None
            subnet_mask = None
            cidr = None
            broadcast = None

            if link_properties is not None:
                interface_name = str(link_properties.getInterfaceName()) if link_properties.getInterfaceName() else None
                addresses = list(link_properties.getLinkAddresses())
                for link_address in addresses:
                    address = link_address.getAddress()
                    host_address = str(address.getHostAddress()) if hasattr(address, "getHostAddress") else str(address)
                    if ":" not in host_address:
                        local_ip = host_address.split("%")[0]
                        prefix = int(link_address.getPrefixLength())
                        cidr = f"{local_ip}/{prefix}"
                        import ipaddress
                        network_obj = ipaddress.IPv4Network(cidr, strict=False)
                        subnet_mask = str(network_obj.netmask)
                        broadcast = str(network_obj.broadcast_address)
                        break
                routes = list(link_properties.getRoutes())
                for route in routes:
                    try:
                        if not route.isDefaultRoute():
                            continue
                    except AttributeError:
                        pass
                    gateway_obj = route.getGateway()
                    if gateway_obj is not None:
                        gateway_text = str(gateway_obj.getHostAddress()).split("%")[0]
                        if ":" not in gateway_text and gateway_text != "0.0.0.0":
                            gateway = gateway_text
                            break
                dns_entries = list(link_properties.getDnsServers())
                for dns in dns_entries:
                    dns_text = str(dns.getHostAddress()).split("%")[0]
                    if ":" not in dns_text:
                        dns_servers.append(dns_text)

            ssid = None
            bssid = None
            signal_strength = None
            frequency = None
            security_type = None
            wifi_capabilities = None
            wifi_evidence_source = "Android WifiInfo"
            if connection_type == "Wi-Fi":
                try:
                    wifi_manager = activity.getSystemService(Context.WIFI_SERVICE)
                    wifi_info = wifi_manager.getConnectionInfo()
                    if wifi_info is not None:
                        raw_ssid = wifi_info.getSSID()
                        ssid = str(raw_ssid).strip('"') if raw_ssid else None
                        if ssid in ("<unknown ssid>", "0"):
                            ssid = None
                        raw_bssid = wifi_info.getBSSID()
                        bssid = str(raw_bssid) if raw_bssid else None
                        signal_strength = int(wifi_info.getRssi()) if hasattr(wifi_info, "getRssi") else None
                        frequency = int(wifi_info.getFrequency()) if hasattr(wifi_info, "getFrequency") else None
                        if hasattr(wifi_info, "getSecurityType"):
                            security_type = self._android_security_name(int(wifi_info.getSecurityType()))
                        try:
                            scan_results = wifi_manager.getScanResults()
                            for scan_result in scan_results:
                                result_ssid = str(scan_result.SSID).strip('"') if hasattr(scan_result, "SSID") else ""
                                if ssid and result_ssid == ssid:
                                    wifi_capabilities = str(scan_result.capabilities) if hasattr(scan_result, "capabilities") else None
                                    wifi_evidence_source = "Android WifiInfo and ScanResult capabilities"
                                    break
                        except Exception as exc:
                            logger.warning("Android Wi-Fi scan results unavailable: %s", exc)
                except Exception as exc:
                    logger.warning("Android Wi-Fi connection details unavailable: %s", exc)

            return NetworkInfo(
                connected=connected,
                connection_type=connection_type,
                interface_name=interface_name,
                local_ip=local_ip,
                subnet_mask=subnet_mask,
                cidr=cidr,
                gateway=gateway,
                broadcast=broadcast,
                dns_servers=dns_servers,
                ssid=ssid,
                bssid=bssid,
                signal_strength=signal_strength,
                signal_strength_unit="dBm" if signal_strength is not None else None,
                frequency=frequency,
                security_type=security_type,
                wifi_evidence_source=wifi_evidence_source,
                wifi_capabilities=wifi_capabilities,
                collected_at=datetime.now(),
            )
        except Exception:
            logger.exception("Android network information collection failed")
            return NetworkInfo(connected=False, connection_type="Unknown", collected_at=datetime.now())

    def _connection_type(self, capabilities, autoclass) -> str:
        if capabilities is None:
            return "Unknown"
        NetworkCapabilities = autoclass("android.net.NetworkCapabilities")
        if capabilities.hasTransport(NetworkCapabilities.TRANSPORT_WIFI):
            return "Wi-Fi"
        if capabilities.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET):
            return "Ethernet"
        if capabilities.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR):
            return "Cellular"
        return "Unknown"

    def _android_security_name(self, security_type: int) -> str:
        names = {
            0: "Open",
            1: "WEP",
            2: "PSK",
            3: "EAP",
            4: "SAE",
            5: "EAP-Suite-B-192",
            6: "OWE",
        }
        return names.get(security_type, "Unknown")
