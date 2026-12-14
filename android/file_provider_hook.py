from pathlib import Path
import xml.etree.ElementTree as ET


ANDROID_NAMESPACE = "http://schemas.android.com/apk/res/android"
PROVIDER_NAME = "org.netguard.netguard.NetGuardFileProvider"
PROVIDER_AUTHORITY = "org.netguard.netguard.fileprovider"
FILE_PROVIDER_PATHS = "android.support.FILE_PROVIDER_PATHS"


def after_apk_build(toolchain):
    manifest_path = (
        Path(toolchain._dist.dist_dir) / "src" / "main" / "AndroidManifest.xml"
    )
    tree = ET.parse(str(manifest_path))
    root = tree.getroot()
    applications = root.findall("application")
    if not applications:
        raise RuntimeError("The Android manifest has no application element.")

    android_name = f"{{{ANDROID_NAMESPACE}}}name"
    main_application = next(
        (
            application
            for application in applications
            if f"{{{ANDROID_NAMESPACE}}}label" in application.attrib
        ),
        applications[-1],
    )
    for application in applications:
        if application is main_application:
            continue
        for child in list(application):
            application.remove(child)
            main_application.append(child)
        root.remove(application)

    providers = [
        child
        for child in main_application
        if child.tag == "provider" and child.attrib.get(android_name) == PROVIDER_NAME
    ]
    provider = providers[0] if providers else ET.SubElement(
        main_application, "provider"
    )
    provider.set(android_name, PROVIDER_NAME)
    provider.set(f"{{{ANDROID_NAMESPACE}}}authorities", PROVIDER_AUTHORITY)
    provider.set(f"{{{ANDROID_NAMESPACE}}}exported", "false")
    provider.set(f"{{{ANDROID_NAMESPACE}}}grantUriPermissions", "true")
    for duplicate in providers[1:]:
        main_application.remove(duplicate)

    metadata = next(
        (
            child
            for child in provider.findall("meta-data")
            if child.attrib.get(android_name) == FILE_PROVIDER_PATHS
        ),
        None,
    )
    if metadata is None:
        metadata = ET.SubElement(provider, "meta-data")
    metadata.set(android_name, FILE_PROVIDER_PATHS)
    metadata.set(f"{{{ANDROID_NAMESPACE}}}resource", "@xml/file_paths")

    ET.register_namespace("android", ANDROID_NAMESPACE)
    tree.write(str(manifest_path), encoding="utf-8", xml_declaration=True)
