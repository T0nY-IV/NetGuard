# NetGuard

NetGuard is a Python/Kivy application for viewing network configuration and
performing authorized local network and target assessments. It is developed on
Windows and packaged for Android with Buildozer and python-for-Android.

The application keeps scan history, device observations, findings, and report
metadata in a local SQLite database. It does not send this database to a cloud
service.

## Features

- **Network overview:** reports the active connection and available interface,
  IPv4, subnet/CIDR, gateway, DNS, and Wi-Fi details through a platform provider.
- **Local network assessment:** discovers responsive hosts on a selected IPv4
  subnet and checks selected TCP ports.
- **Authorized target assessment:** checks selected ports and gathers limited
  HTTP/TLS observations. Confirm that you own or are authorized to assess any
  external target before starting a scan.
- **Device inventory:** stores observed device details, trust labels, notes,
  availability history, and port observations.
- **Wi-Fi security:** assesses available Wi-Fi security evidence, including RSN
  and Protected Management Frames (PMF) information where the platform exposes
  it.
- **Findings and risk summary:** records observations with separate severity
  and confidence values. Risk scores are transparent heuristics, not proof that
  a system is vulnerable.
- **Reports:** creates PDF reports and stores report history locally.

An unresponsive host may still be present: firewalls, client isolation, Android
restrictions, or disabled services can prevent discovery. An open port is an
observation and does not by itself establish a vulnerability.

NetGuard does not require root access and does not provide a feature to kick or
disconnect devices from a network.

## Project layout

```text
main.py                 Application startup and screen wiring
ui/                     Kivy screens, navigation, and reusable components
core/                   Network service, permissions, storage paths, risk logic
platforms/              Windows and Android network-information providers
scanners/               Host discovery, port checks, target validation
database/               SQLite connection, schema, migrations, repositories
device_manager/         Device inventory, history, and availability monitoring
models/                 Shared device, Wi-Fi, and finding models
wifi_security/          Wi-Fi security evidence and PMF assessment
reports/                Report data, PDF generation, and report history
android/                Android FileProvider and build hook
android_res/             Android XML resources
tests/                  Unit and UI smoke tests
```

The UI uses services and repositories rather than calling operating-system
network APIs or issuing database queries directly. The database is initialized
in the app's persistent data directory as `netguard.db`; versioned migrations
extend existing data without replacing the database.

## Run on Windows

Python 3.11 is the tested development runtime. From the project root in
PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If `py -3.11` is unavailable, choose a Python 3.11 installation listed by
`py -0p`.

## Tests

Install pytest in the active virtual environment if it is not already
available, then run the suite:

```powershell
python -m pip install pytest
python -m pytest -q
```

The tests use temporary databases and mock data; they do not populate the
application's database.

## Android build

The Android package is configured in `buildozer.spec` for package ID
`org.netguard.netguard`, Android API 35 (minimum API 24), and `arm64-v8a`.
Build from the project directory in the configured Ubuntu/WSL environment:

```bash
source ~/netguard-buildenv/bin/activate
buildozer android debug
```

The debug APK is written to `bin/`. The latest build completed successfully.
The packaged manifest contains the AndroidX FileProvider used to open and share
reports. The phone was not connected during the latest build, so installation
and runtime behavior on a physical Android device still need verification.

For environment setup, USB debugging, installation, and release-signing
instructions, see [ANDROID_BUILD.md](ANDROID_BUILD.md).

## Platform and privacy notes

- **Windows:** network information is gathered from available Windows
  interfaces and system networking data.
- **Android:** the app uses Android connectivity and Wi-Fi APIs through PyJNIus.
  Android may withhold SSID, BSSID, signal, frequency, or security details
  depending on OS version, permissions, and device state. Missing data is
  reported as unavailable rather than inferred.
- Android requests network and Wi-Fi permissions listed in `buildozer.spec`;
  Wi-Fi identification can require runtime location or nearby-device permission
  depending on Android version.
- The database remains local. Reports are saved under `Documents/NetGuard` on
  desktop and the app-specific external Documents directory on Android, with an
  app-private fallback. Android uses a scoped FileProvider and does not request
  broad storage access.
- Wi-Fi/host visibility and scan results depend on the local network, firewall
  behavior, platform restrictions, and the evidence available to the app.
