from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.checkbox import CheckBox
from kivy.uix.spinner import Spinner
from kivy.clock import Clock

from ui.components import (
    EmptyState,
    InputField,
    NetGuardHeader,
    PrimaryButton,
    ProgressCard,
    SecondaryButton,
    SectionHeader,
    SecurityCard,
)
from ui.theme import PADDING, SECONDARY_TEXT


class ScannerScreen(Screen):
    def __init__(self, network_service=None, scanner_controller=None, **kwargs):
        super().__init__(name="Scanner", **kwargs)
        self.mode = "local"
        self.network_service = network_service
        self.scanner_controller = scanner_controller
        self.current_network_info = None
        self.authorization_checkbox = None
        self.target_field = None
        self.profile_spinner = None
        self.custom_field = None

        root = ScrollView(do_scroll_x=False)
        content = BoxLayout(
            orientation="vertical",
            padding=PADDING,
            spacing=dp(12),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))
        content.add_widget(NetGuardHeader(
            "Network Scanner",
            "Discover devices and assess network exposure.",
        ))

        content.add_widget(SectionHeader("Scan mode"))
        mode_row = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(48))
        local_button = PrimaryButton("Local Network")
        external_button = SecondaryButton("External Target")
        local_button.bind(on_release=lambda *_: self._set_mode("local"))
        external_button.bind(on_release=lambda *_: self._set_mode("external"))
        mode_row.add_widget(local_button)
        mode_row.add_widget(external_button)
        content.add_widget(mode_row)

        self.mode_container = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            size_hint_y=None,
        )
        self.mode_container.bind(minimum_height=self.mode_container.setter("height"))
        content.add_widget(self.mode_container)

        content.add_widget(SectionHeader("Scan controls"))
        controls = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(48))
        start_button = PrimaryButton("Start Scan")
        start_button.bind(on_release=lambda *_: self.start_scan())
        stop_button = SecondaryButton("Stop Scan")
        stop_button.bind(on_release=lambda *_: self.stop_scan())
        controls.add_widget(start_button)
        controls.add_widget(stop_button)
        content.add_widget(controls)
        self.progress_card = ProgressCard("Ready")
        content.add_widget(self.progress_card)

        content.add_widget(SectionHeader("Results"))
        filter_row = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(48))
        for label in ("All", "Open", "Closed", "Filtered"):
            filter_row.add_widget(SecondaryButton(label))
        content.add_widget(filter_row)
        self.results_container = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        self.results_container.bind(minimum_height=self.results_container.setter("height"))
        self.results_container.add_widget(EmptyState(
            "No scan results",
            "Start a scan to collect actual TCP connectivity results.",
        ))
        content.add_widget(self.results_container)

        root.add_widget(content)
        self.add_widget(root)
        self._set_mode("local")

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        self.mode_container.clear_widgets()
        if mode == "local":
            cards = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
            cards.bind(minimum_height=cards.setter("height"))
            self.detected_network_card = SecurityCard("Detected network", "Not available")
            self.local_ip_card = SecurityCard("Local IP", "Not available")
            self.subnet_card = SecurityCard("Subnet", "Not available")
            self.gateway_card = SecurityCard("Gateway", "Not available")
            cards.add_widget(self.detected_network_card)
            cards.add_widget(self.local_ip_card)
            cards.add_widget(self.subnet_card)
            cards.add_widget(self.gateway_card)
            self.mode_container.add_widget(cards)
        else:
            panel = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
            panel.bind(minimum_height=panel.setter("height"))
            self.target_field = InputField("IP address or domain")
            panel.add_widget(self.target_field)
            self.profile_spinner = Spinner(
                text="Common Ports",
                values=["Common Ports", "Web Services", "Database Services", "Remote Access", "Custom"],
                font_size="16sp",
                background_normal="",
                background_color=(30 / 255, 41 / 255, 59 / 255, 1),
                color=(248 / 255, 250 / 255, 252 / 255, 1),
                size_hint_y=None,
                height=dp(48),
            )
            panel.add_widget(self.profile_spinner)
            self.custom_field = InputField("Custom ports, for example 80,443,8080")
            panel.add_widget(self.custom_field)
            consent = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
            self.authorization_checkbox = CheckBox(
                size_hint_x=None,
                width=dp(40),
                color=(0, 212 / 255, 1, 1),
            )
            consent.add_widget(self.authorization_checkbox)
            consent.add_widget(Label(
                text="I own this target or have explicit authorization.",
                color=SECONDARY_TEXT,
                halign="left",
                valign="middle",
            ))
            consent.children[0].bind(size=lambda w, s: setattr(w, "text_size", s))
            panel.add_widget(consent)
            self.mode_container.add_widget(panel)

    def on_pre_enter(self):
        self.refresh()

    def refresh(self) -> None:
        if self.network_service is not None:
            self.network_service.collect_async(self._apply_network_info)

    def _apply_network_info(self, info) -> None:
        Clock.schedule_once(lambda *_: self._update_cards(info), 0)

    def _update_cards(self, info) -> None:
        self.current_network_info = info
        if self.mode != "local":
            return
        network_name = info.interface_name or "Not available"
        self.detected_network_card.set_value(network_name)
        self.local_ip_card.set_value(info.local_ip or "Not available")
        subnet = info.cidr or info.subnet_mask or "Not available"
        self.subnet_card.set_value(subnet)
        self.gateway_card.set_value(info.gateway or "Not available")

    def start_scan(self) -> None:
        if self.scanner_controller is None:
            self.progress_card.status.text = "Scanner controller unavailable"
            return
        self.results_container.clear_widgets()
        self.scanner_controller.set_callbacks(
            lambda progress: Clock.schedule_once(
                lambda *_: self.apply_progress(progress),
                0,
            ),
            lambda result: Clock.schedule_once(
                lambda *_: self.render_result(result),
                0,
            ),
        )
        try:
            if self.mode == "local":
                if self.current_network_info is None or not self.current_network_info.cidr:
                    self.progress_card.status.text = "No active local IPv4 subnet is available"
                    return
                profile = "Common Ports"
                custom = ""
                self.scanner_controller.start_local(
                    self.current_network_info.cidr,
                    profile,
                    custom,
                    require_large_confirmation=False,
                )
            else:
                target = self.target_field.input.text.strip()
                profile = self.profile_spinner.text
                custom = self.custom_field.input.text.strip()
                authorized = self.authorization_checkbox.active
                self.scanner_controller.start_external(
                    target,
                    authorized,
                    profile,
                    custom,
                )
        except ValueError as exc:
            self.progress_card.status.text = str(exc)

    def apply_progress(self, progress: dict) -> None:
        stage = progress.get("stage", "Scanning")
        text = stage
        if "hosts_processed" in progress:
            text += f" | Hosts {progress['hosts_processed']}/{progress.get('hosts_total', 0)}"
        if "ports_checked" in progress:
            text += f" | Ports {progress['ports_checked']}/{progress.get('ports_total', 0)}"
        if "open_ports" in progress:
            text += f" | Open {progress['open_ports']}"
        if progress.get("status"):
            text += f" | {progress['status']}"
        self.progress_card.status.text = text

    def stop_scan(self) -> None:
        if self.scanner_controller is not None:
            self.scanner_controller.cancel()

    def render_result(self, result) -> None:
        status = f"{result.status} | {len(result.devices)} devices | {sum(1 for p in result.ports if p.state == 'Open')} open ports"
        self.progress_card.status.text = status
        self.results_container.clear_widgets()
        if not result.devices and not result.ports:
            self.results_container.add_widget(EmptyState(
                "No results collected",
                "The scan completed without discovered devices or open ports.",
            ))
            return
        for device in result.devices:
            details = f"{device.ip_address} | {device.hostname or 'Hostname unavailable'}"
            if device.mac_address:
                details += f" | MAC {device.mac_address}"
            card = SecurityCard(device.ip_address, details)
            self.results_container.add_widget(card)
        for port in result.ports:
            details = (
                f"{port.target_ip}:{port.port_number} | {port.service_name} | "
                f"{port.state} | {port.response_time_ms or 0:.1f} ms"
            )
            card = SecurityCard(f"{port.target_ip}:{port.port_number}", details)
            self.results_container.add_widget(card)
