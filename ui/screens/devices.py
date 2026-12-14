from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.spinner import Spinner
from kivy.uix.modalview import ModalView
from kivy.clock import Clock

from ui.components import (
    EmptyState,
    InputField,
    NetGuardHeader,
    PrimaryButton,
    SecondaryButton,
    SectionHeader,
    SecurityCard,
    StatisticCard,
    ThemedBox,
)
from ui.theme import PADDING, SUCCESS, WARNING, TEXT, SECONDARY_TEXT, ELEVATED_CARD


class DevicesScreen(Screen):
    def __init__(self, inventory=None, monitor=None, navigation=None, scanner_controller=None, **kwargs):
        super().__init__(name="Devices", **kwargs)
        self.inventory = inventory
        self.monitor = monitor
        self.navigation = navigation
        self.scanner_controller = scanner_controller
        self.all_devices = []
        self.selected_device_id = None
        root = ScrollView(do_scroll_x=False)
        content = BoxLayout(
            orientation="vertical",
            padding=PADDING,
            spacing=dp(12),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))
        content.add_widget(NetGuardHeader("Device Manager", "Monitor devices on your network"))

        content.add_widget(SectionHeader("Device summary"))
        summary = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(192))
        self.total_card = StatisticCard("Total devices", 0)
        self.trusted_card = StatisticCard("Trusted devices", 0, SUCCESS)
        self.unknown_card = StatisticCard("Unknown devices", 0, WARNING)
        self.online_card = StatisticCard("Online devices", 0, SUCCESS)
        summary.add_widget(self.total_card)
        summary.add_widget(self.trusted_card)
        summary.add_widget(self.unknown_card)
        summary.add_widget(self.online_card)
        content.add_widget(summary)

        content.add_widget(SectionHeader("Search and filters"))
        controls = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        controls.bind(minimum_height=controls.setter("height"))
        self.search_field = InputField("Search name, IP, MAC, or hostname")
        controls.add_widget(self.search_field)
        self.filter_spinner = Spinner(
            text="All",
            values=["All", "Online", "Offline", "Trusted", "Unknown", "Ignored"],
            font_size="16sp",
            background_normal="",
            background_color=(30 / 255, 41 / 255, 59 / 255, 1),
            color=TEXT,
            size_hint_y=None,
            height=dp(48),
        )
        self.sort_spinner = Spinner(
            text="Last seen",
            values=["Last seen", "First discovered", "Device name", "Availability", "Trust status"],
            font_size="16sp",
            background_normal="",
            background_color=(30 / 255, 41 / 255, 59 / 255, 1),
            color=TEXT,
            size_hint_y=None,
            height=dp(48),
        )
        controls.add_widget(self.filter_spinner)
        controls.add_widget(self.sort_spinner)
        content.add_widget(controls)

        monitor_row = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(48))
        refresh = PrimaryButton("Refresh")
        refresh.bind(on_release=lambda *_: self.refresh())
        start_monitor = SecondaryButton("Start monitoring")
        start_monitor.bind(on_release=lambda *_: self.start_monitoring())
        monitor_row.add_widget(refresh)
        monitor_row.add_widget(start_monitor)
        content.add_widget(monitor_row)

        content.add_widget(SectionHeader("Devices"))
        self.device_list = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        self.device_list.bind(minimum_height=self.device_list.setter("height"))
        self.device_list.add_widget(EmptyState(
            "No devices discovered",
            "Discovered devices will appear here after a local network scan.",
        ))
        content.add_widget(self.device_list)
        root.add_widget(content)
        self.add_widget(root)

        self.search_field.input.bind(text=lambda *_: self.apply_filters())
        self.filter_spinner.bind(text=lambda *_: self.apply_filters())
        self.sort_spinner.bind(text=lambda *_: self.apply_filters())

    def on_pre_enter(self):
        self.refresh()

    def refresh(self) -> None:
        if self.inventory is None:
            return
        self.all_devices = self.inventory.repository.get_all()
        self.apply_filters()

    def start_monitoring(self) -> None:
        if self.monitor is not None:
            self.monitor.start(interval_seconds=300)
            Clock.schedule_once(lambda *_: self.refresh(), 0)

    def apply_filters(self) -> None:
        if self.inventory is None:
            return
        query = self.search_field.input.text.strip().lower()
        filter_name = self.filter_spinner.text
        devices = list(self.all_devices)
        if query:
            devices = [
                device for device in devices
                if query in " ".join([
                    str(device.get("custom_name") or ""),
                    str(device.get("ip_address") or ""),
                    str(device.get("mac_address") or ""),
                    str(device.get("hostname") or ""),
                ]).lower()
            ]
        if filter_name == "Online":
            devices = [device for device in devices if device.get("availability_status") == "Online"]
        elif filter_name == "Offline":
            devices = [device for device in devices if device.get("availability_status") == "Offline"]
        elif filter_name in ("Trusted", "Unknown", "Ignored"):
            devices = [device for device in devices if device.get("trust_status") == filter_name]

        sort_name = self.sort_spinner.text
        if sort_name == "Device name":
            devices.sort(key=lambda item: (item.get("custom_name") or item.get("hostname") or item["ip_address"]).lower())
        elif sort_name == "First discovered":
            devices.sort(key=lambda item: item.get("first_seen") or "", reverse=True)
        elif sort_name == "Availability":
            devices.sort(key=lambda item: item.get("availability_status") or "")
        elif sort_name == "Trust status":
            devices.sort(key=lambda item: item.get("trust_status") or "")
        else:
            devices.sort(key=lambda item: item.get("last_seen") or "", reverse=True)

        total = len(self.all_devices)
        trusted = sum(1 for item in self.all_devices if item.get("trust_status") == "Trusted")
        unknown = sum(1 for item in self.all_devices if item.get("trust_status") == "Unknown")
        online = sum(1 for item in self.all_devices if item.get("availability_status") == "Online")
        self.total_card.set_value(total)
        self.trusted_card.set_value(trusted)
        self.unknown_card.set_value(unknown)
        self.online_card.set_value(online)
        self.device_list.clear_widgets()
        if not devices:
            self.device_list.add_widget(EmptyState(
                "No matching devices",
                "No device matches the current search or filter.",
            ))
            return
        for device in devices:
            name = device.get("custom_name") or device.get("hostname") or "Unnamed device"
            card = ThemedBox(
                orientation="vertical",
                padding=dp(12),
                spacing=dp(8),
                size_hint_y=None,
            )
            card.bind(minimum_height=card.setter("height"))
            card.add_widget(SecurityCard(
                name,
                f"{device.get('ip_address') or 'Unknown IP'} | "
                f"{device.get('device_type') or 'Unknown'} | "
                f"{device.get('availability_status') or 'Unknown'} | "
                f"{device.get('trust_status') or 'Unknown'}",
            ))
            open_button = SecondaryButton("View details")
            open_button.bind(on_release=lambda *_device, selected=device: self.open_detail(selected))
            card.add_widget(open_button)
            self.device_list.add_widget(card)

    def open_detail(self, device) -> None:
        if self.inventory is not None:
            device = self.inventory.repository.get_details(device["id"]) or device
        view = ModalView(size_hint=(0.94, 0.86), background="")
        card = ThemedBox(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(8),
            background=ELEVATED_CARD,
            size_hint_y=None,
        )
        card.bind(minimum_height=card.setter("height"))
        card.add_widget(SecurityCard("Device", device.get("custom_name") or device.get("hostname") or "Unnamed device"))
        card.add_widget(SectionHeader("Device information"))
        fields = (
            ("IPv4 address", "ip_address"),
            ("IPv6 address", "ipv6_address"),
            ("MAC address", "mac_address"),
            ("Hostname", "hostname"),
            ("Manufacturer", "manufacturer"),
            ("Device category", "device_type"),
            ("Classification confidence", "classification_confidence"),
            ("Availability", "availability_status"),
            ("Trust status", "trust_status"),
            ("Discovery source", "discovery_source"),
            ("First seen", "first_seen"),
            ("Last seen", "last_seen"),
            ("Last available", "last_available"),
            ("Last status change", "last_status_change"),
            ("Notes", "notes"),
        )
        for title, key in fields:
            card.add_widget(SecurityCard(title, str(device.get(key) or "Not available")))

        card.add_widget(SectionHeader("Observed services"))
        ports = device.get("ports") or []
        if ports:
            for port in ports:
                details = (
                    f"{port.get('protocol') or 'Unknown'} / "
                    f"{port.get('port_number') or 'Unknown'} — "
                    f"{port.get('state') or 'Unknown'}; "
                    f"{port.get('service_name') or 'Service not identified'}\n"
                    f"Observed: {port.get('last_checked') or 'Unknown'}"
                )
                card.add_widget(SecurityCard("Port observation", details))
        else:
            card.add_widget(SecurityCard(
                "Port observations",
                "No port results are recorded for this device.",
            ))

        card.add_widget(SectionHeader("Recent device history"))
        events = device.get("events") or []
        if events:
            for event in events:
                description = event.get("description") or event.get("event_type") or "Event"
                values = ""
                if event.get("previous_value") or event.get("new_value"):
                    values = (
                        f"\n{event.get('previous_value') or 'Not available'}"
                        f" -> {event.get('new_value') or 'Not available'}"
                    )
                card.add_widget(SecurityCard(
                    str(event.get("created_at") or event.get("event_type") or "Event"),
                    f"{description}{values}",
                ))
        else:
            card.add_widget(SecurityCard("History", "No history is recorded."))

        monitoring = device.get("monitoring") or []
        card.add_widget(SectionHeader("Recent availability checks"))
        if monitoring:
            for check in monitoring:
                card.add_widget(SecurityCard(
                    str(check.get("checked_at") or "Availability check"),
                    f"{check.get('check_status') or 'Unknown'} via "
                    f"{check.get('check_method') or 'Unknown method'}"
                    + (
                        f" — {check['response_time']:.1f} ms"
                        if isinstance(check.get("response_time"), (int, float))
                        else ""
                    ),
                ))
        else:
            card.add_widget(SecurityCard(
                "Availability checks",
                "No monitoring checks are recorded.",
            ))

        name_field = InputField("Custom device name")
        name_field.input.text = device.get("custom_name") or ""
        card.add_widget(name_field)
        notes_field = InputField("Notes")
        notes_field.input.text = device.get("notes") or ""
        card.add_widget(notes_field)

        actions = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(156))
        rename = PrimaryButton("Rename")
        rename.bind(on_release=lambda *_: self._rename_device(device["id"], name_field.input.text))
        notes = SecondaryButton("Save notes")
        notes.bind(on_release=lambda *_: self._save_notes(device["id"], notes_field.input.text))
        trusted = SecondaryButton("Trusted")
        trusted.bind(on_release=lambda *_: self._set_trust(device["id"], "Trusted"))
        unknown = SecondaryButton("Unknown")
        unknown.bind(on_release=lambda *_: self._set_trust(device["id"], "Unknown"))
        ignored = SecondaryButton("Ignored")
        ignored.bind(on_release=lambda *_: self._set_trust(device["id"], "Ignored"))
        scan_selected = SecondaryButton("Scan selected")
        scan_selected.bind(on_release=lambda *_: self._scan_selected(device))
        actions.add_widget(rename)
        actions.add_widget(trusted)
        actions.add_widget(unknown)
        actions.add_widget(ignored)
        actions.add_widget(notes)
        actions.add_widget(scan_selected)
        card.add_widget(actions)

        close = SecondaryButton("Close")
        close.bind(on_release=lambda *_: view.dismiss())
        card.add_widget(close)
        details = ScrollView(do_scroll_x=False)
        details.add_widget(card)
        view.add_widget(details)
        view.open()

    def _rename_device(self, device_id: int, name: str) -> None:
        if self.inventory:
            self.inventory.rename(device_id, name)
            self.refresh()

    def _set_trust(self, device_id: int, status: str) -> None:
        if self.inventory:
            self.inventory.set_trust_status(device_id, status)
            self.refresh()

    def _save_notes(self, device_id: int, notes: str) -> None:
        if self.inventory:
            self.inventory.update_notes(device_id, notes)
            self.refresh()

    def _scan_selected(self, device) -> None:
        if self.navigation is not None:
            self.navigation.switch_name("Scanner")
