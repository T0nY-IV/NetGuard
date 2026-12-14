import os
import sys
import logging


LOGGER = logging.getLogger("NetGuard")
FILE_PROVIDER_AUTHORITY = "org.netguard.netguard.fileprovider"


def _is_android() -> bool:
    return sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ


def _android_content_uri(file_path: str):
    from jnius import autoclass

    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    file_provider = autoclass("androidx.core.content.FileProvider")
    file = autoclass("java.io.File")(file_path)
    return activity, file_provider.getUriForFile(
        activity,
        FILE_PROVIDER_AUTHORITY,
        file,
    )


def open_report(file_path: str) -> bool:
    if not file_path or not os.path.isfile(file_path):
        return False
    try:
        if sys.platform.startswith("win"):
            os.startfile(file_path)
            return True
        if _is_android():
            from jnius import autoclass

            activity, uri = _android_content_uri(file_path)
            intent = autoclass("android.content.Intent")()
            intent.setAction(intent.ACTION_VIEW)
            intent.setDataAndType(uri, "application/pdf")
            intent.addFlags(intent.FLAG_GRANT_READ_URI_PERMISSION)
            activity.startActivity(intent)
            return True
        return False
    except Exception:
        LOGGER.exception("Could not open PDF report: %s", file_path)
        return False


def share_report(file_path: str) -> bool:
    if not file_path or not os.path.isfile(file_path):
        return False
    if _is_android():
        try:
            from jnius import autoclass

            activity, uri = _android_content_uri(file_path)
            Intent = autoclass("android.content.Intent")
            ClipData = autoclass("android.content.ClipData")
            intent = Intent()
            intent.setAction(Intent.ACTION_SEND)
            intent.setType("application/pdf")
            intent.putExtra(Intent.EXTRA_STREAM, uri)
            intent.setClipData(
                ClipData.newUri(activity.getContentResolver(), "NetGuard report", uri)
            )
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            chooser = Intent.createChooser(intent, "Share NetGuard report")
            activity.startActivity(chooser)
            return True
        except Exception:
            LOGGER.exception("Could not share PDF report: %s", file_path)
            return False
    if sys.platform.startswith("win"):
        return open_report(file_path)
    return False
