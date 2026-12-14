from kivy.metrics import dp
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView

from ui.components import BaseButton, SecondaryButton, ThemedBox
from ui.theme import ELEVATED_CARD, PRIMARY, SECONDARY_BACKGROUND, SECONDARY_TEXT, TEXT


class NavigationItem(BaseButton):
    def __init__(self, label: str, screen_name: str, **kwargs):
        super().__init__(
            label,
            background=SECONDARY_BACKGROUND,
            color=SECONDARY_TEXT,
            size_hint=(1, 1),
            padding=dp(4),
            **kwargs,
        )
        self.screen_name = screen_name
        self.label.font_size = "11sp"
        self.set_active(False)

    def set_active(self, active: bool) -> None:
        self.background = ELEVATED_CARD if active else SECONDARY_BACKGROUND
        self._color.rgba = self.background
        self.label.color = PRIMARY if active else SECONDARY_TEXT


class BottomNavigationBar(ThemedBox):
    def __init__(self, screen_manager, **kwargs):
        super().__init__(
            orientation="horizontal",
            background=SECONDARY_BACKGROUND,
            radius=16,
            size_hint_y=None,
            height=dp(72),
            padding=(dp(4), dp(6)),
            spacing=dp(2),
            **kwargs,
        )
        self.screen_manager = screen_manager
        self.items = []
        self._active_screen = "Dashboard"
        destinations = (
            ("Home", "Dashboard"),
            ("Scan", "Scanner"),
            ("Wi-Fi", "Wifi"),
            ("Devices", "Devices"),
            ("More", "More"),
        )
        for label, name in destinations:
            item = NavigationItem(label, name)
            item.bind(on_release=lambda _, selected=item: self.switch_to(selected))
            self.items.append(item)
            self.add_widget(item)
        self._sync_active()

    def switch_to(self, item: NavigationItem) -> None:
        if item.screen_name == "More":
            self._active_screen = "More"
            self._sync_active()
            self._open_more()
            return
        self.switch_name(item.screen_name)

    def switch_name(self, name: str) -> None:
        if name not in self.screen_manager.screen_names:
            return
        self.screen_manager.current = name
        self._active_screen = name
        self._sync_active()

    def _sync_active(self) -> None:
        active = self._active_screen
        if active not in {item.screen_name for item in self.items}:
            active = "More"
        for item in self.items:
            item.set_active(item.screen_name == active)

    def _open_more(self) -> None:
        view = ModalView(
            size_hint=(1, None),
            height=dp(220),
            pos_hint={"x": 0, "y": 0.02},
            background="",
            auto_dismiss=True,
        )
        sheet = ThemedBox(
            orientation="vertical",
            background=SECONDARY_BACKGROUND,
            radius=20,
            padding=(dp(16), dp(12), dp(16), dp(32)),
            spacing=dp(8),
        )
        sheet.add_widget(Label(
            text="[b]More[/b]",
            markup=True,
            color=TEXT,
            font_size="18sp",
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(32),
        ))
        for label, screen_name in (("Reports", "Reports"), ("Settings", "Settings")):
            button = SecondaryButton(label, size_hint_y=None, height=dp(48))
            button.bind(
                on_release=lambda *_args, name=screen_name: self._select_more_screen(name, view)
            )
            sheet.add_widget(button)
        view.add_widget(sheet)
        view.bind(on_dismiss=lambda *_: self._sync_active())
        view.open()

    def _select_more_screen(self, name: str, view: ModalView) -> None:
        self.switch_name(name)
        view.dismiss()
