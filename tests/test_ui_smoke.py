from kivy.uix.screenmanager import ScreenManager

from ui.navigation import BottomNavigationBar
from ui.screens.dashboard import DashboardScreen
from ui.screens.scanner import ScannerScreen
from ui.screens.wifi import WifiScreen
from ui.screens.devices import DevicesScreen
from ui.screens.reports import ReportsScreen
from ui.screens.settings import SettingsScreen


def test_all_phase_two_screens_build_and_navigation_switches():
    manager = ScreenManager()
    navigation = BottomNavigationBar(manager)
    manager.add_widget(DashboardScreen(navigation, None))
    manager.add_widget(ScannerScreen(None, None))
    manager.add_widget(WifiScreen(None))
    manager.add_widget(DevicesScreen())
    manager.add_widget(ReportsScreen())
    manager.add_widget(SettingsScreen())

    expected = ("Dashboard", "Scanner", "Wifi", "Devices", "Reports", "Settings")
    assert tuple(manager.screen_names) == expected
    assert tuple(item.screen_name for item in navigation.items) == (
        "Dashboard",
        "Scanner",
        "Wifi",
        "Devices",
        "More",
    )

    for name in expected:
        navigation.switch_name(name)
        assert manager.current == name
