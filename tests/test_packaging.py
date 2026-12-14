from pathlib import Path
from types import SimpleNamespace
import importlib.util
import xml.etree.ElementTree as ET


def test_buildozer_android_configuration():
    spec_path = Path(__file__).resolve().parents[1] / "buildozer.spec"
    spec = spec_path.read_text(encoding="utf-8")
    assert "title = NetGuard" in spec
    assert "package.name = netguard" in spec
    assert "version = 1.0.0" in spec
    assert "android.minapi = 24" in spec
    assert "android.api = 35" in spec
    assert "requirements = python3,cython==0.29.37,kivy==2.2.1" in spec
    assert "android.archs = arm64-v8a" in spec
    assert "POST_NOTIFICATIONS" in spec
    assert "android.gradle_dependencies = androidx.core:core:1.13.1" in spec
    assert "android.add_src = android/src" in spec
    assert "android.add_resources = android_res" in spec
    assert "p4a.hook = android/file_provider_hook.py" in spec


def test_android_pdf_file_provider_paths_are_configured():
    root = Path(__file__).resolve().parents[1]
    paths = ET.parse(root / "android_res" / "xml" / "file_paths.xml").getroot()
    configured_paths = {
        child.tag: child.attrib["path"]
        for child in paths
    }
    assert configured_paths["external-files-path"] == "Documents/NetGuard/"
    assert configured_paths["files-path"] == "reports/"


def test_android_manifest_hook_merges_provider_into_single_application(tmp_path):
    root = Path(__file__).resolve().parents[1]
    android_namespace = "http://schemas.android.com/apk/res/android"
    android_name = f"{{{android_namespace}}}name"
    manifest_path = tmp_path / "src" / "main" / "AndroidManifest.xml"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(
        f"""<manifest xmlns:android="{android_namespace}">
  <application>
    <provider android:name="org.netguard.netguard.NetGuardFileProvider" />
  </application>
  <application android:label="NetGuard">
    <activity android:name="org.kivy.android.PythonActivity" />
  </application>
</manifest>""",
        encoding="utf-8",
    )
    hook_path = root / "android" / "file_provider_hook.py"
    spec = importlib.util.spec_from_file_location("file_provider_hook", hook_path)
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)

    hook.after_apk_build(SimpleNamespace(
        _dist=SimpleNamespace(dist_dir=str(tmp_path))
    ))

    manifest = ET.parse(manifest_path).getroot()
    applications = manifest.findall("application")
    assert len(applications) == 1
    assert applications[0].find("activity").attrib[android_name] == (
        "org.kivy.android.PythonActivity"
    )
    provider = applications[0].find("provider")
    assert provider is not None
    assert provider.attrib[android_name] == "org.netguard.netguard.NetGuardFileProvider"
    assert provider.attrib[
        f"{{{android_namespace}}}authorities"
    ] == "org.netguard.netguard.fileprovider"
    metadata = provider.find("meta-data")
    assert metadata.attrib[android_name] == "android.support.FILE_PROVIDER_PATHS"
    assert metadata.attrib[f"{{{android_namespace}}}resource"] == "@xml/file_paths"
