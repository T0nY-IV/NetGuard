"""NetGuard - Windows-compatible Kivy application."""

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import ScreenManager

from ui.navigation import BottomNavigationBar
from ui.screens.dashboard import DashboardScreen
from ui.screens.scanner import ScannerScreen
from ui.screens.wifi import WifiScreen
from ui.screens.devices import DevicesScreen
from ui.screens.reports import ReportsScreen
from ui.screens.settings import SettingsScreen
from ui.theme import BACKGROUND
from core.network_service import NetworkService
from core.storage_paths import get_reports_directory
from core.permissions import (
    request_android_network_permissions,
    request_android_notification_permission,
)
import sys
import os
from core.logging_setup import configure_logging


class NetGuardApp(App):
    title = "NetGuard"

    def build(self):
        configure_logging(self.user_data_dir).info("NetGuard startup")
        Window.clearcolor = BACKGROUND
        is_android = sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ
        if is_android:
            Window.softinput_mode = "below_target"
        else:
            Window.minimum_width = 320
            Window.minimum_height = 480

        root_padding = (0, dp(24), 0, dp(24)) if is_android else 0
        root = BoxLayout(orientation="vertical", padding=root_padding)
        manager = ScreenManager()
        navigation = BottomNavigationBar(manager)
        network_service = NetworkService()
        database_path = os.path.join(self.user_data_dir, "netguard.db")
        os.makedirs(self.user_data_dir, exist_ok=True)
        from scanners.scanner_controller import ScannerController
        from database.repository import ScanRepository
        from database.database_manager import DatabaseManager
        database_manager = DatabaseManager(database_path)
        device_connection = database_manager.connection
        from device_manager.device_inventory import DeviceInventory
        from device_manager.device_monitor import DeviceMonitor
        device_inventory = DeviceInventory(device_connection)
        device_monitor = DeviceMonitor(device_connection)
        scanner_controller = ScannerController(database_path, inventory=device_inventory, connection=device_connection)
        wifi_repository = ScanRepository(device_connection)
        from reports.report_manager import ReportManager
        reports_directory = get_reports_directory(self.user_data_dir, android=is_android)
        report_manager = ReportManager(
            device_connection,
            reports_directory,
            legacy_reports_directory=os.path.join(self.user_data_dir, "reports"),
        )
        self.database_manager = database_manager
        manager.add_widget(DashboardScreen(navigation, network_service, database_manager))
        manager.add_widget(ScannerScreen(network_service, scanner_controller))
        manager.add_widget(WifiScreen(network_service, wifi_repository))
        manager.add_widget(DevicesScreen(device_inventory, device_monitor, navigation, scanner_controller))
        manager.add_widget(ReportsScreen(report_manager, database_manager))
        manager.add_widget(SettingsScreen())
        navigation.switch_name("Dashboard")

        root.add_widget(manager)
        root.add_widget(navigation)
        self.navigation = navigation
        self.manager = manager
        return root

    def on_start(self):
        Window.bind(on_keyboard=self._on_keyboard)
        if sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ:
            request_android_network_permissions()
            request_android_notification_permission()

    def _on_keyboard(self, _window, key, _scan, _text, modifiers):
        if key in (27, 1001):
            if self.manager.current != "Dashboard":
                self.navigation.switch_name("Dashboard")
                return True
        return False


if __name__ == "__main__":
    NetGuardApp().run()
