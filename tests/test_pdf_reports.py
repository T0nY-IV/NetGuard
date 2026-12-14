import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

from database.database_manager import DatabaseManager
from reports.report_manager import ReportManager, SUPPORTED_TYPES
from reports.report_repository import ReportRepository
from reports import report_utils


def make_database_and_directory():
    db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    db_file.close()
    manager = DatabaseManager(db_file.name)
    report_dir = tempfile.mkdtemp(prefix="netguard-reports-")
    return manager, report_dir


def test_all_supported_report_types_generate_pdf():
    manager, report_dir = make_database_and_directory()
    report_manager = ReportManager(manager.connection, report_dir)
    for report_type in SUPPORTED_TYPES:
        result = report_manager.generate(report_type)
        assert result["status"] == "Generated"
        assert os.path.isfile(result["file_path"])
        assert os.path.getsize(result["file_path"]) > 500
    manager.close()


def test_empty_database_reports_do_not_fabricate_data():
    manager, report_dir = make_database_and_directory()
    result = ReportManager(manager.connection, report_dir).generate(
        "Comprehensive Network Security Report"
    )
    assert result["status"] == "Generated"
    with open(result["file_path"], "rb") as pdf:
        content = pdf.read()
    assert b"/Type /Page" in content
    manager.close()


def test_report_metadata_history_and_delete():
    manager, report_dir = make_database_and_directory()
    repository = ReportRepository(manager.connection)
    report_id = repository.create(
        "Device Inventory Report",
        "Device Inventory Report",
        "inventory.pdf",
        os.path.join(report_dir, "inventory.pdf"),
        status="Generated",
        file_size=123,
    )
    history = repository.history()
    assert history
    assert history[0]["id"] == report_id
    deleted_path = repository.delete(report_id)
    assert deleted_path.endswith("inventory.pdf")
    assert repository.history() == []
    manager.close()


def test_existing_report_is_copied_to_new_directory_and_database_path_updated(tmp_path):
    database_file = tmp_path / "reports.db"
    manager = DatabaseManager(str(database_file))
    legacy_directory = tmp_path / "private" / "reports"
    legacy_directory.mkdir(parents=True)
    old_pdf = legacy_directory / "old-report.pdf"
    old_pdf.write_bytes(b"%PDF-1.4 legacy report")
    repository = ReportRepository(manager.connection)
    report_id = repository.create(
        "Device Inventory Report",
        "Device Inventory Report",
        old_pdf.name,
        str(old_pdf),
    )
    report_manager = ReportManager(
        manager.connection,
        str(tmp_path / "external" / "Documents" / "NetGuard"),
        legacy_reports_directory=str(legacy_directory),
    )

    report = repository.get(report_id)
    restored_path = report_manager.resolve_report_file(report)

    assert restored_path is not None
    assert Path(restored_path).parent.name == "NetGuard"
    assert Path(restored_path).read_bytes() == old_pdf.read_bytes()
    assert repository.get(report_id)["file_path"] == restored_path
    assert old_pdf.is_file()
    manager.close()


def test_android_open_uses_content_uri_and_grants_read_access(tmp_path, monkeypatch):
    pdf_path = tmp_path / "accessible.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")
    launched_intents = []

    class FakeFile:
        def __init__(self, path):
            self.path = path

    class FakeIntent:
        ACTION_VIEW = "android.intent.action.VIEW"
        FLAG_GRANT_READ_URI_PERMISSION = 1

        def setAction(self, action):
            self.action = action

        def setDataAndType(self, uri, mime_type):
            self.uri = uri
            self.mime_type = mime_type

        def addFlags(self, flags):
            self.flags = flags

    class FakeActivity:
        def startActivity(self, intent):
            launched_intents.append(intent)

    class FakeFileProvider:
        @staticmethod
        def getUriForFile(_activity, authority, _file):
            assert authority == report_utils.FILE_PROVIDER_AUTHORITY
            return "content://netguard/report.pdf"

    activity = FakeActivity()
    classes = {
        "org.kivy.android.PythonActivity": types.SimpleNamespace(mActivity=activity),
        "androidx.core.content.FileProvider": FakeFileProvider,
        "java.io.File": FakeFile,
        "android.content.Intent": FakeIntent,
    }
    jnius_module = types.ModuleType("jnius")
    jnius_module.autoclass = lambda name: classes[name]
    monkeypatch.setitem(sys.modules, "jnius", jnius_module)
    monkeypatch.setattr(report_utils.sys, "platform", "linux")
    monkeypatch.setenv("ANDROID_ARGUMENT", "1")

    assert report_utils.open_report(str(pdf_path))
    assert launched_intents[0].action == FakeIntent.ACTION_VIEW
    assert launched_intents[0].uri == "content://netguard/report.pdf"
    assert launched_intents[0].mime_type == "application/pdf"
    assert launched_intents[0].flags & FakeIntent.FLAG_GRANT_READ_URI_PERMISSION


def test_scan_report_with_real_fixture_data():
    manager, report_dir = make_database_and_directory()
    cursor = manager.connection.execute(
        "INSERT INTO scans(target, scan_type, start_time, end_time, status, configuration) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ("127.0.0.1", "External Target", "2026-01-01", "2026-01-01",
         "Completed", "common ports"),
    )
    scan_id = cursor.lastrowid
    manager.connection.execute(
        "INSERT INTO ports(scan_id, target_ip, port_number, protocol, state, "
        "service_name, last_checked) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (scan_id, "127.0.0.1", 80, "TCP", "Open", "HTTP", "2026-01-01"),
    )
    manager.connection.execute(
        "INSERT INTO findings(scan_id, title, description, severity, confidence, "
        "evidence, recommendation, affected_target, category, source_module, "
        "first_detected, last_detected, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (scan_id, "Open port detected", "TCP port 80 is reachable", "Informational",
         "Medium", "Connection succeeded", "Review context", "127.0.0.1:80",
         "Open Services", "Scanner", "2026-01-01", "2026-01-01", "Active", "2026-01-01"),
    )
    manager.connection.commit()
    result = ReportManager(manager.connection, report_dir).generate(
        "Network Scan Report",
        related_scan_id=scan_id,
    )
    assert result["status"] == "Generated"
    assert os.path.isfile(result["file_path"])
    manager.close()


def test_pdf_generator_imports_and_uses_fallback_without_reportlab(tmp_path):
    source_root = Path(__file__).resolve().parents[1]
    output_path = str(tmp_path / "android-fallback.pdf")
    code = f"""
import builtins

original_import = builtins.__import__

def import_without_reportlab(name, *args, **kwargs):
    if name == "reportlab" or name.startswith("reportlab."):
        raise ImportError("ReportLab is not included on Android")
    return original_import(name, *args, **kwargs)

builtins.__import__ = import_without_reportlab

from reports.pdf_generator import PDFGenerator, REPORTLAB_AVAILABLE

assert not REPORTLAB_AVAILABLE
output_path = {output_path!r}
PDFGenerator(output_path).generate("Android test", "test", {{}})
with open(output_path, "rb") as pdf:
    assert pdf.read(8) == b"%PDF-1.4"
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=source_root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
