from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.label import Label
from kivy.clock import Clock
from concurrent.futures import ThreadPoolExecutor

from ui.components import (
    EmptyState,
    NetGuardHeader,
    PrimaryButton,
    SectionHeader,
    SecurityCard,
    StatisticCard,
)
from ui.theme import DANGER, PADDING, SUCCESS


class DashboardScreen(Screen):
    def __init__(self, navigation, network_service=None, database_manager=None, **kwargs):
        super().__init__(name="Dashboard", **kwargs)
        self.navigation = navigation
        self.network_service = network_service
        self.database_manager = database_manager
        self.db_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="netguard-dashboard")

        root = ScrollView(do_scroll_x=False)
        content = BoxLayout(
            orientation="vertical",
            padding=PADDING,
            spacing=dp(12),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))

        content.add_widget(NetGuardHeader("NetGuard", "Network security assessment"))

        content.add_widget(SectionHeader("Network status"))
        network = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        network.bind(minimum_height=network.setter("height"))
        self.connection_card = SecurityCard("Connection", "Not available")
        self.ssid_card = SecurityCard("SSID", "Not available")
        self.local_ip_card = SecurityCard("Local IP", "Not available")
        self.gateway_card = SecurityCard("Gateway", "Not available")
        network.add_widget(self.connection_card)
        network.add_widget(self.ssid_card)
        network.add_widget(self.local_ip_card)
        network.add_widget(self.gateway_card)
        content.add_widget(network)
        refresh = PrimaryButton("Refresh Network Information")
        refresh.bind(on_release=lambda *_: self.refresh())
        content.add_widget(refresh)

        content.add_widget(SectionHeader("Security overview"))
        statistics = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(192))
        self.devices_card = StatisticCard("Devices discovered", 0)
        self.scans_card = StatisticCard("Open ports", 0)
        self.findings_card = StatisticCard("Security findings", 0)
        self.critical_card = StatisticCard("Critical findings", 0, DANGER)
        statistics.add_widget(self.devices_card)
        statistics.add_widget(self.scans_card)
        statistics.add_widget(self.findings_card)
        statistics.add_widget(self.critical_card)
        content.add_widget(statistics)

        content.add_widget(SectionHeader("Risk summary"))
        risk = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(192))
        self.risk_critical = StatisticCard("Critical", 0, DANGER)
        self.risk_high = StatisticCard("High", 0, DANGER)
        self.risk_medium = StatisticCard("Medium", 0)
        self.risk_low = StatisticCard("Low", 0)
        risk.add_widget(self.risk_critical)
        risk.add_widget(self.risk_high)
        risk.add_widget(self.risk_medium)
        risk.add_widget(self.risk_low)
        content.add_widget(risk)

        content.add_widget(SectionHeader("Quick actions"))
        actions = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, height=dp(160))
        local = PrimaryButton("Scan Local Network")
        local.bind(on_release=lambda *_: navigation.switch_name("Scanner"))
        external = PrimaryButton("Scan External Target")
        external.bind(on_release=lambda *_: navigation.switch_name("Scanner"))
        wifi = PrimaryButton("Wi-Fi Security Check")
        wifi.bind(on_release=lambda *_: navigation.switch_name("Wifi"))
        actions.add_widget(local)
        actions.add_widget(external)
        actions.add_widget(wifi)
        content.add_widget(actions)

        content.add_widget(SectionHeader("Recent activity"))
        self.recent_container = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        self.recent_container.bind(minimum_height=self.recent_container.setter("height"))
        self.recent_container.add_widget(EmptyState(
            "No recent activity",
            "Completed scans and findings will appear here after an assessment.",
        ))
        content.add_widget(self.recent_container)
        root.add_widget(content)
        self.add_widget(root)

    def on_pre_enter(self):
        self.refresh()

    def refresh(self) -> None:
        if self.network_service is not None:
            self.network_service.collect_async(self._apply_network_info)
        self.refresh_database()

    def refresh_database(self) -> None:
        if self.database_manager is None:
            return
        future = self.db_executor.submit(self._collect_database_summary)
        future.add_done_callback(
            lambda completed: Clock.schedule_once(
                lambda *_: self._apply_database_summary(completed.result()),
                0,
            )
            if completed.exception() is None
            else None
        )

    def _collect_database_summary(self) -> dict:
        from database.repositories.dashboard_repository import DashboardRepository
        repository = DashboardRepository(self.database_manager.connection)
        return {
            "summary": repository.get_summary(),
            "scans": repository.get_recent_scans(),
            "events": repository.get_recent_events(),
        }

    def _apply_database_summary(self, data: dict) -> None:
        summary = data["summary"]
        counts = summary["finding_counts"]
        self.devices_card.set_value(summary["total_devices"])
        self.scans_card.set_value(summary["open_ports"])
        self.findings_card.set_value(summary["active_findings"])
        self.critical_card.set_value(counts["Critical"])
        self.risk_critical.set_value(counts["Critical"])
        self.risk_high.set_value(counts["High"])
        self.risk_medium.set_value(counts["Medium"])
        self.risk_low.set_value(counts["Low"])
        self.recent_container.clear_widgets()
        items = []
        for scan in data["scans"][:5]:
            items.append(f"{scan['scan_type']} | {scan['target']} | {scan['status']}")
        for event in data["events"][:5]:
            items.append(f"{event['event_type']} | {event['description'] or ''}")
        if not items:
            self.recent_container.add_widget(EmptyState(
                "No recent activity",
                "Completed scans and findings will appear here after an assessment.",
            ))
            return
        for item in items:
            self.recent_container.add_widget(SecurityCard("Recent activity", item))

    def _apply_network_info(self, info) -> None:
        Clock.schedule_once(lambda *_: self._update_cards(info), 0)

    def _update_cards(self, info) -> None:
        connection = "Connected" if info.connected else "Disconnected"
        if info.connection_type != "Unknown":
            connection = f"{connection} ({info.connection_type})"
        self.connection_card.set_value(connection)
        self.ssid_card.set_value(info.ssid or "Not available")
        self.local_ip_card.set_value(info.local_ip or "Not available")
        self.gateway_card.set_value(info.gateway or "Not available")
