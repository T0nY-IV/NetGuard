from pathlib import Path

from core import storage_paths


def test_android_reports_use_app_specific_external_documents_directory(tmp_path, monkeypatch):
    external_documents = tmp_path / "external" / "Documents"
    monkeypatch.setattr(
        storage_paths,
        "_android_external_documents_directory",
        lambda: str(external_documents),
    )

    reports = Path(storage_paths.get_reports_directory(str(tmp_path / "private"), android=True))

    assert reports == external_documents / "NetGuard"
    assert reports.is_dir()


def test_desktop_reports_use_documents_netguard_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    reports = Path(storage_paths.get_reports_directory(str(tmp_path / "private"), android=False))

    assert reports == tmp_path / "Documents" / "NetGuard"
    assert reports.is_dir()


def test_android_reports_fall_back_to_private_app_data_when_external_storage_unavailable(
    tmp_path, monkeypatch, caplog
):
    def unavailable():
        raise OSError("external volume unavailable")

    monkeypatch.setattr(storage_paths, "_android_external_documents_directory", unavailable)

    reports = Path(storage_paths.get_reports_directory(str(tmp_path / "private"), android=True))

    assert reports == tmp_path / "private" / "reports" / "NetGuard"
    assert reports.is_dir()
    assert "using app data instead" in caplog.text


def test_reports_fall_back_when_external_directory_cannot_be_created(tmp_path, monkeypatch, caplog):
    unavailable_path = tmp_path / "not-a-directory"
    unavailable_path.write_text("file", encoding="utf-8")
    monkeypatch.setattr(
        storage_paths,
        "_android_external_documents_directory",
        lambda: str(unavailable_path),
    )

    reports = Path(storage_paths.get_reports_directory(str(tmp_path / "private"), android=True))

    assert reports == tmp_path / "private" / "reports" / "NetGuard"
    assert reports.is_dir()
    assert "Could not create report directory" in caplog.text
