from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.clock import Clock

from ui.components import (
    EmptyState,
    FindingCard,
    InputField,
    NetGuardHeader,
    PrimaryButton,
    SectionHeader,
    SecurityCard,
)
from ui.theme import PADDING
from kivy.uix.spinner import Spinner
from wifi_security.security_checker import run_wifi_security_assessment
from wifi_security.lab_validator import LabAssessment, validate_lab_assessment
from datetime import datetime


class WifiScreen(Screen):
    def __init__(self, network_service=None, repository=None, **kwargs):
        super().__init__(name="Wifi", **kwargs)
        self.network_service = network_service
        self.repository = repository
        self.assessment = None
        root = ScrollView(do_scroll_x=False)
        content = BoxLayout(
            orientation="vertical",
            padding=PADDING,
            spacing=dp(12),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))
        content.add_widget(NetGuardHeader("Wi-Fi Security", "Assess wireless network protection"))

        content.add_widget(SectionHeader("Connected network"))
        network = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        network.bind(minimum_height=network.setter("height"))
        self.ssid_card = SecurityCard("SSID", "Not available")
        self.bssid_card = SecurityCard("BSSID", "Not available")
        self.signal_card = SecurityCard("Signal", "Not available")
        self.security_card = SecurityCard("Security protocol", "Not available")
        network.add_widget(self.ssid_card)
        network.add_widget(self.bssid_card)
        network.add_widget(self.signal_card)
        network.add_widget(self.security_card)
        content.add_widget(network)

        content.add_widget(SectionHeader("Protected Management Frames"))
        pmf = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        pmf.bind(minimum_height=pmf.setter("height"))
        self.mfpc_card = SecurityCard("MFPC", "Insufficient information")
        self.mfpr_card = SecurityCard("MFPR", "Insufficient information")
        self.pmf_card = SecurityCard("PMF assessment", "Insufficient Information")
        self.confidence_card = SecurityCard("Confidence", "Unverified")
        pmf.add_widget(self.mfpc_card)
        pmf.add_widget(self.mfpr_card)
        pmf.add_widget(self.pmf_card)
        pmf.add_widget(self.confidence_card)
        content.add_widget(pmf)

        content.add_widget(SectionHeader("Security recommendations"))
        self.recommendations_container = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        self.recommendations_container.bind(minimum_height=self.recommendations_container.setter("height"))
        self.recommendations_container.add_widget(FindingCard(
            "Insufficient evidence",
            "Record access-point configuration or obtain supported RSN evidence.",
            "Low",
        ))
        content.add_widget(self.recommendations_container)

        content.add_widget(SectionHeader("Laboratory validation"))
        lab = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        lab.bind(minimum_height=lab.setter("height"))
        self.lab_model = InputField("Access-point model")
        self.lab_manufacturer = InputField("Manufacturer")
        self.lab_firmware = InputField("Firmware version")
        self.lab_security = Spinner(
            text="Unknown",
            values=["Open", "WEP", "WPA", "WPA2", "WPA3", "WPA/WPA2 Enterprise", "WPA3 Enterprise", "Unknown"],
            font_size="16sp",
            background_normal="",
            background_color=(30 / 255, 41 / 255, 59 / 255, 1),
            color=(248 / 255, 250 / 255, 252 / 255, 1),
            size_hint_y=None,
            height=dp(48),
        )
        self.lab_pmf = Spinner(
            text="Unknown",
            values=["Disabled", "Optional", "Required", "Unknown"],
            font_size="16sp",
            background_normal="",
            background_color=(30 / 255, 41 / 255, 59 / 255, 1),
            color=(248 / 255, 250 / 255, 252 / 255, 1),
            size_hint_y=None,
            height=dp(48),
        )
        self.lab_client = InputField("Client device")
        self.lab_android = InputField("Android version")
        self.lab_expected = InputField("Expected PMF behavior")
        self.lab_observed = InputField("Observed client behavior")
        self.lab_logs = InputField("Router log observations")
        self.lab_notes = InputField("Additional notes")
        for widget in (
            self.lab_model,
            self.lab_manufacturer,
            self.lab_firmware,
            self.lab_security,
            self.lab_pmf,
            self.lab_client,
            self.lab_android,
            self.lab_expected,
            self.lab_observed,
            self.lab_logs,
            self.lab_notes,
        ):
            lab.add_widget(widget)
        save_lab = PrimaryButton("Save Laboratory Assessment")
        save_lab.bind(on_release=lambda *_: self.save_lab_assessment())
        lab.add_widget(save_lab)
        content.add_widget(lab)

        content.add_widget(SectionHeader("Assessment history"))
        self.history_container = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        self.history_container.bind(minimum_height=self.history_container.setter("height"))
        self.history_container.add_widget(EmptyState(
            "No saved assessments",
            "Create a laboratory assessment to store it locally.",
        ))
        content.add_widget(self.history_container)
        root.add_widget(content)
        self.add_widget(root)

    def on_pre_enter(self):
        self.refresh()

    def refresh(self) -> None:
        if self.network_service is not None:
            self.network_service.collect_async(self._apply_network_info)

    def _apply_network_info(self, info) -> None:
        Clock.schedule_once(lambda *_: self._update_cards(info), 0)

    def _update_cards(self, info) -> None:
        self.ssid_card.set_value(info.ssid or "Not available")
        self.bssid_card.set_value(info.bssid or "Not available")
        if info.signal_strength is not None:
            unit = getattr(info, "signal_strength_unit", None) or ""
            signal = f"{info.signal_strength}{unit}"
        else:
            signal = "Not available"
        if info.frequency is not None:
            signal += f" / {info.frequency} MHz"
        self.signal_card.set_value(signal)
        self.security_card.set_value(info.security_type or "Not available")

        evidence = getattr(info, "wifi_capabilities", None) or getattr(info, "security_type", None) or ""
        source = getattr(info, "wifi_evidence_source", None) or "Insufficient evidence"
        self.assessment = run_wifi_security_assessment(info)
        self.mfpc_card.set_value("Insufficient information")
        self.mfpr_card.set_value("Insufficient information")
        self.pmf_card.set_value(self.assessment.pmf_status)
        self.confidence_card.set_value(self.assessment.confidence)
        self.recommendations_container.clear_widgets()
        if not self.assessment.recommendations:
            self.recommendations_container.add_widget(FindingCard(
                "No unsupported assumptions",
                "No evidence-based recommendation is available.",
                "Low",
            ))
        else:
            for recommendation in self.assessment.recommendations:
                self.recommendations_container.add_widget(FindingCard(
                    "Recommendation",
                    recommendation,
                    "Medium",
                ))
        if self.repository is not None:
            self.repository.save_wifi_assessment(
                info.ssid,
                info.bssid,
                self.assessment,
            )
        self.refresh_history()

    def save_lab_assessment(self) -> None:
        if self.repository is None:
            return
        try:
            test_result = validate_lab_assessment(
                self.lab_pmf.text,
                self.lab_expected.input.text,
                self.lab_observed.input.text,
                self.lab_logs.input.text,
            )
        except ValueError as exc:
            test_result = f"Insufficient evidence: {exc}"
        lab = LabAssessment(
            access_point_model=self.lab_model.input.text.strip(),
            manufacturer=self.lab_manufacturer.input.text.strip(),
            firmware_version=self.lab_firmware.input.text.strip(),
            security_mode=self.lab_security.text,
            configured_pmf=self.lab_pmf.text,
            client_device=self.lab_client.input.text.strip(),
            android_version=self.lab_android.input.text.strip(),
            expected_behavior=self.lab_expected.input.text.strip(),
            observed_behavior=self.lab_observed.input.text.strip(),
            router_logs=self.lab_logs.input.text.strip(),
            test_result=test_result,
            notes=self.lab_notes.input.text.strip(),
            created_at=datetime.now(),
        )
        self.repository.save_lab_assessment(lab)
        self.refresh_history()

    def refresh_history(self) -> None:
        if self.repository is None:
            return
        labs = self.repository.get_wifi_lab_history()
        assessments = self.repository.get_wifi_assessment_history()
        self.history_container.clear_widgets()
        if not labs and not assessments:
            self.history_container.add_widget(EmptyState(
                "No saved assessments",
                "Create a laboratory assessment to store it locally.",
            ))
            return
        for lab in labs[:10]:
            self.history_container.add_widget(FindingCard(
                "Lab: " + (lab.get("access_point_model") or "Unknown access point"),
                lab.get("test_result") or "Manual review required",
                "Medium",
            ))
