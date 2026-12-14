from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.switch import Switch
from kivy.uix.label import Label

from ui.components import ConfirmationDialog, NetGuardHeader, SecondaryButton, SectionHeader, SecurityCard
from ui.theme import PADDING, SECONDARY_TEXT


class SettingsRow(BoxLayout):
    def __init__(self, title: str, widget=None, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(52),
            padding=(dp(12), dp(4)),
            spacing=dp(8),
            **kwargs,
        )
        label = Label(
            text=title,
            color=SECONDARY_TEXT,
            halign="left",
            valign="middle",
        )
        label.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(label)
        if widget is not None:
            self.add_widget(widget)


class SettingsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(name="Settings", **kwargs)
        root = ScrollView(do_scroll_x=False)
        content = BoxLayout(
            orientation="vertical",
            padding=PADDING,
            spacing=dp(12),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))
        content.add_widget(NetGuardHeader("Settings"))

        content.add_widget(SectionHeader("Scanner configuration"))
        content.add_widget(SecurityCard("Connection timeout", "Coming in a later phase"))
        content.add_widget(SecurityCard("Maximum concurrency", "Coming in a later phase"))
        content.add_widget(SecurityCard("Default port profile", "Common Ports"))
        content.add_widget(SecurityCard("Scan history retention", "Coming in a later phase"))

        content.add_widget(SectionHeader("Security preferences"))
        for title in (
            "Require authorized scanning confirmation",
            "Notifications",
            "Security alert preferences",
        ):
            content.add_widget(SettingsRow(title, Switch(active=False)))

        content.add_widget(SectionHeader("Appearance"))
        content.add_widget(SettingsRow("Dark theme", Switch(active=True)))
        content.add_widget(SettingsRow("Accent color", Switch(active=True)))

        content.add_widget(SectionHeader("Data management"))
        content.add_widget(SettingsRow("Database", SecurityCard("Status", "Not initialized")))
        clear_history = SecondaryButton("Clear history")
        clear_history.bind(on_release=lambda *_: ConfirmationDialog(
            "Clear Scan History",
            "This destructive action requires database support and will ask for confirmation in a later phase.",
            "Close",
        ).open())
        content.add_widget(SettingsRow("Clear scan history", clear_history))
        delete_data = SecondaryButton("Delete data")
        delete_data.bind(on_release=lambda *_: ConfirmationDialog(
            "Delete All Application Data",
            "This destructive action is not implemented. No data will be deleted.",
            "Close",
        ).open())
        content.add_widget(SettingsRow("Delete all application data", delete_data))

        content.add_widget(SectionHeader("About"))
        content.add_widget(SecurityCard("NetGuard", "Version 0.1.0"))
        content.add_widget(SecurityCard("Description", "A mobile network security assessment and monitoring tool."))
        content.add_widget(SecurityCard("Development", "Windows / Kivy / Phase 2 UI"))

        clear = content.children[0] if content.children else None
        root.add_widget(content)
        self.add_widget(root)
