from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Event
import os
import shutil

from reports.pdf_generator import PDFGenerator
from reports.report_data import ReportData
from reports.report_repository import ReportRepository


SUPPORTED_TYPES = (
    "Comprehensive Network Security Report",
    "Network Scan Report",
    "Wi-Fi Security Report",
    "Device Inventory Report",
)


class ReportManager:
    def __init__(self, connection, reports_directory: str,
                 progress_callback=None, completion_callback=None,
                 legacy_reports_directory: str = None):
        self.connection = connection
        self.reports_directory = reports_directory
        Path(reports_directory).mkdir(parents=True, exist_ok=True)
        self.legacy_reports_directory = (
            Path(legacy_reports_directory) if legacy_reports_directory else None
        )
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.repository = ReportRepository(connection)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="netguard-report")
        self.cancel_event = Event()
        self.generating = False

    def resolve_report_file(self, report: dict):
        report_id = report.get("id")
        file_name = Path(report.get("file_name") or "").name
        if not file_name:
            return None

        current_directory = Path(self.reports_directory).resolve()
        stored_path = report.get("file_path")
        if stored_path:
            path = Path(stored_path)
            if path.is_file():
                try:
                    path.resolve().relative_to(current_directory)
                    return str(path)
                except ValueError:
                    pass

        legacy_path = None
        if self.legacy_reports_directory is not None:
            legacy_directory = self.legacy_reports_directory.resolve()
            candidates = []
            if stored_path:
                candidates.append(Path(stored_path))
            candidates.append(legacy_directory / file_name)
            for candidate in candidates:
                if not candidate.is_file():
                    continue
                try:
                    candidate.resolve().relative_to(legacy_directory)
                except ValueError:
                    continue
                legacy_path = candidate
                break

        if legacy_path is None:
            return None

        destination = Path(self.reports_directory) / file_name
        if destination.exists():
            destination = Path(self.reports_directory) / (
                f"{report_id}-{file_name}" if report_id is not None else f"restored-{file_name}"
            )
        shutil.copy2(str(legacy_path), str(destination))
        if report_id is not None:
            self.repository.update_file_path(report_id, destination.name, str(destination))
        return str(destination)

    def cancel(self) -> None:
        self.cancel_event.set()

    def generate_async(self, report_type: str, related_scan_id=None,
                       assessment_id=None) -> None:
        if self.generating:
            raise RuntimeError("A report is already being generated.")
        if report_type not in SUPPORTED_TYPES:
            raise ValueError("Unsupported report type.")
        self.generating = True
        self.cancel_event.clear()
        self.executor.submit(
            self.generate,
            report_type,
            related_scan_id,
            assessment_id,
        )

    def generate(self, report_type: str, related_scan_id=None,
                 assessment_id=None) -> dict:
        if report_type not in SUPPORTED_TYPES:
            raise ValueError("Unsupported report type.")
        report_id = f"NG-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        safe_type = report_type.lower().replace(" ", "-").replace("/", "-")
        file_name = f"{safe_type}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"
        file_path = os.path.join(self.reports_directory, file_name)
        metadata_id = self.repository.create(
            report_type,
            report_type,
            file_name,
            "",
            related_scan_id,
            "Generating",
            0,
        )
        try:
            data = ReportData(self.connection)
            if report_type == "Network Scan Report":
                report_data = data.network_scan(related_scan_id)
            elif report_type == "Wi-Fi Security Report":
                report_data = data.wifi(assessment_id)
            elif report_type == "Device Inventory Report":
                report_data = data.devices()
            else:
                report_data = data.comprehensive()

            def progress(value):
                if self.progress_callback:
                    self.progress_callback(value)

            output = PDFGenerator(file_path).generate(
                report_type,
                str(metadata_id),
                report_data,
                progress_callback=progress,
            )
            if self.cancel_event.is_set():
                self.repository.update_status(metadata_id, "Cancelled", file_path, os.path.getsize(output))
                result = {"status": "Cancelled", "report_id": metadata_id, "file_path": file_path}
            else:
                file_size = os.path.getsize(output)
                self.repository.update_status(metadata_id, "Generated", output, file_size)
                result = {"status": "Generated", "report_id": metadata_id, "file_path": output}
        except Exception as exc:
            self.repository.update_status(metadata_id, "Failed")
            result = {"status": "Failed", "report_id": metadata_id, "error": str(exc)}
        finally:
            self.generating = False
            if self.completion_callback:
                self.completion_callback(result)
        return result
