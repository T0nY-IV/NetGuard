import logging
import os
import sys
from pathlib import Path


LOGGER = logging.getLogger("NetGuard")


def _is_android() -> bool:
    return sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ


def _android_external_documents_directory() -> str:
    from jnius import autoclass

    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    environment = autoclass("android.os.Environment")
    directory = activity.getExternalFilesDir(environment.DIRECTORY_DOCUMENTS)
    if directory is None:
        raise OSError("Android external documents storage is unavailable.")
    return str(directory.getAbsolutePath())


def get_reports_directory(app_data_directory: str, android=None) -> str:
    if android is None:
        android = _is_android()

    if android:
        try:
            reports_directory = Path(_android_external_documents_directory()) / "NetGuard"
        except Exception as exc:
            LOGGER.warning(
                "Could not access Android external report storage; using app data instead: %s",
                exc,
            )
            reports_directory = Path(app_data_directory) / "reports" / "NetGuard"
    else:
        reports_directory = Path.home() / "Documents" / "NetGuard"

    try:
        reports_directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        fallback_directory = Path(app_data_directory) / "reports" / "NetGuard"
        LOGGER.warning(
            "Could not create report directory %s; using app data instead: %s",
            reports_directory,
            exc,
        )
        fallback_directory.mkdir(parents=True, exist_ok=True)
        reports_directory = fallback_directory
    return str(reports_directory)
