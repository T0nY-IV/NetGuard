from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.spinner import Spinner
from kivy.clock import Clock

from ui.components import (
    ConfirmationDialog,
    EmptyState,
    NetGuardHeader,
    PrimaryButton,
    SecondaryButton,
    SectionHeader,
    StatisticCard,
    ThemedBox,
    SecurityCard,
)
from ui.theme import DANGER, PADDING, TEXT
from reports.report_utils import open_report, share_report
import os


class ReportsScreen(Screen):
    def __init__(self, report_manager=None, database_manager=None, **kwargs):
        super().__init__(name="Reports", **kwargs)
        self.report_manager = report_manager
        self.database_manager = database_manager
        root = ScrollView(do_scroll_x=False)
        content = BoxLayout(
            orientation="vertical",
            padding=PADDING,
            spacing=dp(12),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))
        content.add_widget(NetGuardHeader("Security Reports", "Review assessment history"))

        content.add_widget(SectionHeader("Report summary"))
        summary = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(192))
        self.scans_card = StatisticCard("Total scans", 0)
        self.findings_card = StatisticCard("Total findings", 0)
        self.high_card = StatisticCard("High-risk findings", 0, DANGER)
        self.last_card = StatisticCard("Last assessment", "None")
        summary.add_widget(self.scans_card)
        summary.add_widget(self.findings_card)
        summary.add_widget(self.high_card)
        summary.add_widget(self.last_card)
        content.add_widget(summary)

        content.add_widget(SectionHeader("Create report"))
        self.report_type = Spinner(
            text="Comprehensive Network Security Report",
            values=[
                "Comprehensive Network Security Report",
                "Network Scan Report",
                "Wi-Fi Security Report",
                "Device Inventory Report",
            ],
            font_size="16sp",
            background_normal="",
            background_color=(30 / 255, 41 / 255, 59 / 255, 1),
            color=TEXT,
            size_hint_y=None,
            height=dp(48),
        )
        content.add_widget(self.report_type)
        generate_row = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(48))
        generate = PrimaryButton("Generate PDF")
        generate.bind(on_release=lambda *_: self.generate_report())
        cancel = SecondaryButton("Cancel")
        cancel.bind(on_release=lambda *_: self.cancel_report())
        generate_row.add_widget(generate)
        generate_row.add_widget(cancel)
        content.add_widget(generate_row)
        self.status_card = SecurityCard("Generation status", "Ready")
        content.add_widget(self.status_card)

        content.add_widget(SectionHeader("Report history"))
        self.history_container = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
        )
        self.history_container.bind(minimum_height=self.history_container.setter("height"))
        content.add_widget(self.history_container)
        root.add_widget(content)
        self.add_widget(root)

    def on_pre_enter(self):
        self.refresh_history()

    def generate_report(self) -> None:
        if self.report_manager is None:
            self.status_card.set_value("Report manager unavailable")
            return
        try:
            self.report_manager.progress_callback = lambda value: Clock.schedule_once(
                lambda *_: self.status_card.set_value(f"Generating PDF: {value}%"),
                0,
            )
            self.report_manager.completion_callback = lambda result: Clock.schedule_once(
                lambda *_result, value=result: self.report_completed(value),
                0,
            )
            self.report_manager.generate_async(self.report_type.text)
            self.status_card.set_value("Generating PDF")
        except RuntimeError as exc:
            self.status_card.set_value(str(exc))
        except ValueError as exc:
            self.status_card.set_value(str(exc))

    def cancel_report(self) -> None:
        if self.report_manager is not None:
            self.report_manager.cancel()
            self.status_card.set_value("Cancellation requested")

    def report_completed(self, result) -> None:
        self.status_card.set_value(
            f"{result['status']}"
            + (f": {result.get('file_path')}" if result.get("file_path") else "")
        )
        self.refresh_history()

    def refresh_history(self) -> None:
        if self.database_manager is None:
            return
        try:
            reports = self.report_manager.repository.history()
        except Exception:
            reports = []
        self.history_container.clear_widgets()
        if not reports:
            self.history_container.add_widget(EmptyState(
                "No reports yet",
                "Generate a report from real stored assessment data.",
            ))
        for report in reports:
            card = ThemedBox(
                orientation="vertical",
                padding=dp(12),
                spacing=dp(6),
                size_hint_y=None,
            )
            card.bind(minimum_height=card.setter("height"))
            card.add_widget(SecurityCard(report["report_title"], f"{report['report_type']} | {report['status']}"))
            card.add_widget(SecurityCard("Created", str(report["created_at"])))
            actions = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(48))
            preview = SecondaryButton("Open")
            preview.bind(on_release=lambda *_record, item=report: self.open_report(item))
            share = SecondaryButton("Share")
            share.bind(on_release=lambda *_record, item=report: self.share_report(item))
            delete = SecondaryButton("Delete")
            delete.bind(on_release=lambda *_record, item=report: self.delete_report(item))
            actions.add_widget(preview)
            actions.add_widget(share)
            actions.add_widget(delete)
            card.add_widget(actions)
            self.history_container.add_widget(card)
        self.refresh_summary()

    def refresh_summary(self) -> None:
        if self.database_manager is None:
            return
        connection = self.database_manager.connection
        total_scans = connection.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
        total_findings = connection.execute(
            "SELECT COUNT(*) FROM findings "
            "WHERE COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk')"
        ).fetchone()[0]
        high_findings = connection.execute(
            "SELECT COUNT(*) FROM findings "
            "WHERE severity IN ('Critical','High') "
            "AND COALESCE(status,'Active') NOT IN ('Resolved','Accepted Risk')"
        ).fetchone()[0]
        last = connection.execute(
            "SELECT start_time FROM scans ORDER BY start_time DESC LIMIT 1"
        ).fetchone()
        self.scans_card.set_value(total_scans)
        self.findings_card.set_value(total_findings)
        self.high_card.set_value(high_findings)
        self.last_card.set_value(last[0] if last else "None")

    def open_report(self, report) -> None:
        try:
            file_path = (
                self.report_manager.resolve_report_file(report)
                if self.report_manager is not None
                else report.get("file_path")
            )
        except OSError as exc:
            self.status_card.set_value(f"Could not restore PDF: {exc}")
            return
        if not file_path or not os.path.isfile(file_path):
            self.status_card.set_value("PDF file is missing from NetGuard report storage")
        elif not open_report(file_path):
            self.status_card.set_value("Could not open PDF; check for a compatible PDF viewer")
        else:
            self.status_card.set_value(f"Opening PDF: {file_path}")

    def share_report(self, report) -> None:
        try:
            file_path = (
                self.report_manager.resolve_report_file(report)
                if self.report_manager is not None
                else report.get("file_path")
            )
        except OSError as exc:
            self.status_card.set_value(f"Could not restore PDF: {exc}")
            return
        if not file_path or not os.path.isfile(file_path):
            self.status_card.set_value("PDF file is missing from NetGuard report storage")
        elif not share_report(file_path):
            self.status_card.set_value("Could not share PDF; check Android sharing availability")

    def delete_report(self, report) -> None:
        ConfirmationDialog(
            "Delete report",
            "Remove this report from history and delete its local PDF file?",
            "Delete",
            confirm_callback=lambda: self.confirm_delete_report(report),
        ).open()

    def confirm_delete_report(self, report) -> None:
        if self.report_manager is None:
            return
        file_path = self.report_manager.repository.delete(report["id"])
        if file_path and os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass
        self.refresh_history()
