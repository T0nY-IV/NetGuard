from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput

from ui.theme import (
    BORDER,
    CARD,
    DANGER,
    ELEVATED_CARD,
    PRIMARY,
    SECONDARY_TEXT,
    SUCCESS,
    TEXT,
    WARNING,
)


class ThemedBox(BoxLayout):
    def __init__(self, background=CARD, radius=12, **kwargs):
        super().__init__(**kwargs)
        self.background = background
        self.radius = dp(radius)
        with self.canvas.before:
            self._color = Color(*background)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._update_background, size=self._update_background)

    def _update_background(self, *_args):
        self._rect.pos = self.pos
        self._rect.size = self.size


class NetGuardHeader(BoxLayout):
    def __init__(self, title: str, subtitle: str = "", **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(72), spacing=dp(12), **kwargs)
        left = BoxLayout(orientation="vertical")
        title_label = Label(
            text=f"[b]{title}[/b]",
            markup=True,
            color=TEXT,
            font_size="22sp",
            halign="left",
            valign="bottom",
        )
        title_label.bind(size=lambda w, s: setattr(w, "text_size", s))
        left.add_widget(title_label)
        if subtitle:
            sub = Label(
                text=subtitle,
                color=SECONDARY_TEXT,
                font_size="13sp",
                halign="left",
                valign="top",
            )
            sub.bind(size=lambda w, s: setattr(w, "text_size", s))
            left.add_widget(sub)
        self.add_widget(left)

        indicator = ThemedBox(
            orientation="vertical",
            background=ELEVATED_CARD,
            size_hint=(None, None),
            width=dp(44),
            height=dp(44),
            padding=dp(10),
            radius=14,
        )
        indicator.add_widget(Label(text="N", color=PRIMARY, bold=True, font_size="18sp"))
        self.add_widget(indicator)


class SectionHeader(Label):
    def __init__(self, text: str, **kwargs):
        super().__init__(
            text=f"[b]{text}[/b]",
            markup=True,
            color=TEXT,
            font_size="16sp",
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(44),
            **kwargs,
        )
        self.bind(size=lambda w, s: setattr(w, "text_size", s))


class SecurityCard(ThemedBox):
    def __init__(self, title: str, value: str = "Not available", **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(88))
        super().__init__(orientation="vertical", padding=dp(14), spacing=dp(6), **kwargs)
        title_label = Label(
            text=title,
            color=SECONDARY_TEXT,
            font_size="13sp",
            size_hint_y=None,
            height=dp(22),
            halign="left",
            valign="middle",
        )
        title_label.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.value_label = Label(
            text=value,
            color=TEXT,
            font_size="16sp",
            bold=True,
            size_hint_y=None,
            height=dp(28),
            halign="left",
            valign="top",
        )
        self.value_label.bind(texture_size=self._resize_for_value)
        self.bind(width=self._set_value_width)
        self.add_widget(title_label)
        self.add_widget(self.value_label)
        self._set_value_width()

    def set_value(self, value: str) -> None:
        self.value_label.text = value

    def _set_value_width(self, *_args):
        self.value_label.text_size = (max(dp(1), self.width - dp(28)), None)

    def _resize_for_value(self, _label, texture_size):
        value_height = max(dp(28), texture_size[1] + dp(2))
        self.value_label.height = value_height
        self.height = max(dp(88), dp(22 + 6 + 28) + value_height)


class StatisticCard(ThemedBox):
    def __init__(self, title: str, value: int = 0, severity=None, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(4),
            size_hint_y=None,
            height=dp(92),
            **kwargs,
        )
        self.value_label = Label(
            text=str(value),
            color=severity or PRIMARY,
            font_size="24sp",
            bold=True,
            size_hint_y=None,
            height=dp(36),
            halign="left",
            valign="middle",
        )
        self.value_label.bind(size=lambda w, s: setattr(w, "text_size", s))
        title_label = Label(
            text=title,
            color=SECONDARY_TEXT,
            font_size="11sp",
            size_hint_y=None,
            height=dp(32),
            halign="left",
            valign="top",
        )
        title_label.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(self.value_label)
        self.add_widget(title_label)

    def set_value(self, value) -> None:
        self.value_label.text = str(value)


class StatusBadge(ThemedBox):
    def __init__(self, text: str, color=SECONDARY_TEXT, **kwargs):
        super().__init__(
            orientation="horizontal",
            background=ELEVATED_CARD,
            size_hint=(None, None),
            width=max(dp(64), dp(len(text) * 7)),
            height=dp(28),
            padding=(dp(8), dp(4)),
            **kwargs,
        )
        label = Label(text=text, color=color, font_size="11sp", bold=True)
        self.add_widget(label)


class BaseButton(ButtonBehavior, ThemedBox):
    def __init__(self, text: str, background=CARD, color=TEXT, **kwargs):
        kwargs.setdefault("padding", dp(10))
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(48))
        super().__init__(orientation="horizontal", background=background, **kwargs)
        self.label = Label(
            text=text,
            color=color,
            bold=True,
            font_size="14sp",
            halign="center",
            valign="middle",
        )
        self.label.bind(size=lambda widget, size: setattr(widget, "text_size", size))
        self.add_widget(self.label)


class PrimaryButton(BaseButton):
    def __init__(self, text: str, **kwargs):
        super().__init__(text, background=PRIMARY, color=(11 / 255, 17 / 255, 32 / 255, 1), **kwargs)


class SecondaryButton(BaseButton):
    def __init__(self, text: str, **kwargs):
        super().__init__(text, background=ELEVATED_CARD, color=TEXT, **kwargs)


class InputField(BoxLayout):
    def __init__(self, hint: str = "", password: bool = False, multiline: bool = False, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(56), **kwargs)
        self.input = TextInput(
            hint_text=hint,
            password=password,
            multiline=multiline,
            font_size="16sp",
            background_normal="",
            background_active="",
            background_color=ELEVATED_CARD,
            foreground_color=TEXT,
            hint_text_color=SECONDARY_TEXT,
            cursor_color=PRIMARY,
            padding=[dp(12), dp(12)],
        )
        self.add_widget(self.input)


class EmptyState(ThemedBox):
    def __init__(self, title: str, description: str, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(20),
            spacing=dp(8),
            size_hint_y=None,
            height=dp(140),
            **kwargs,
        )
        heading = Label(text=title, color=TEXT, bold=True, font_size="15sp")
        body = Label(
            text=description,
            color=SECONDARY_TEXT,
            font_size="12sp",
            halign="center",
            valign="middle",
        )
        body.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(heading)
        self.add_widget(body)


class FindingCard(ThemedBox):
    def __init__(self, title: str, description: str, severity: str = "Low", **kwargs):
        severity_colors = {"Low": SUCCESS, "Medium": WARNING, "High": DANGER, "Critical": DANGER}
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(124))
        super().__init__(orientation="vertical", padding=dp(14), spacing=dp(6), **kwargs)
        top = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
        top.add_widget(Label(
            text=title,
            color=TEXT,
            bold=True,
            font_size="14sp",
            halign="left",
            valign="middle",
        ))
        top.children[0].bind(size=lambda w, s: setattr(w, "text_size", s))
        top.add_widget(StatusBadge(severity, severity_colors.get(severity, SECONDARY_TEXT)))
        self.add_widget(top)
        body = Label(
            text=description,
            color=SECONDARY_TEXT,
            font_size="13sp",
            halign="left",
            valign="top",
        )
        body.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(body)


class DeviceCard(ThemedBox):
    def __init__(self, name: str, ip_address: str, **kwargs):
        super().__init__(orientation="vertical", padding=dp(14), spacing=dp(6), **kwargs)
        self.add_widget(Label(text=name, color=TEXT, bold=True, halign="left"))
        self.add_widget(Label(text=ip_address, color=SECONDARY_TEXT, halign="left"))


class ProgressCard(ThemedBox):
    def __init__(self, status: str = "Ready", **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(72))
        super().__init__(orientation="vertical", padding=dp(14), spacing=dp(8), **kwargs)
        self.status = Label(text=status, color=SECONDARY_TEXT, halign="left", valign="middle")
        self.status.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(self.status)


class ConfirmationDialog(ModalView):
    def __init__(self, title: str, message: str, confirm_text: str = "Confirm",
                 confirm_callback=None, **kwargs):
        super().__init__(size_hint=(0.92, None), height=dp(288), background="", **kwargs)
        card = ThemedBox(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(12),
            background=ELEVATED_CARD,
        )
        card.add_widget(Label(text=title, color=TEXT, bold=True, size_hint_y=None, height=dp(36)))
        body = Label(
            text=message,
            color=SECONDARY_TEXT,
            halign="center",
            valign="middle",
        )
        body.bind(size=lambda w, s: setattr(w, "text_size", s))
        card.add_widget(body)
        buttons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        cancel = SecondaryButton("Cancel")
        cancel.bind(on_release=lambda *_: self.dismiss())
        confirm = PrimaryButton(confirm_text)
        def confirmed(*_args):
            self.dismiss()
            if confirm_callback:
                confirm_callback()
        confirm.bind(on_release=confirmed)
        buttons.add_widget(cancel)
        buttons.add_widget(confirm)
        card.add_widget(buttons)
        self.add_widget(card)
