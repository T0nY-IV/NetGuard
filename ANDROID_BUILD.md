# Android Build and Deployment

## Current build status

- The debug APK builds successfully with the current `buildozer.spec`.
- Package ID: `org.netguard.netguard`.
- Android API: 35; minimum API: 24.
- Architecture: `arm64-v8a`.
- APK output: `bin/netguard-1.0.0-arm64-v8a-debug.apk`.
- The APK manifest has been checked for the report FileProvider declaration.
- No Android device was attached during the latest build, so installation and
  on-device behavior have not been verified.

## Build environment

The tested environment uses Ubuntu 22.04 under WSL2, JDK 17, Buildozer 1.6.0,
Cython 0.29.37, Android SDK/build-tools 35, and the NDK selected by
python-for-Android.

Install the base Ubuntu packages:

```bash
sudo apt update
sudo apt install -y openjdk-17-jdk python3-pip python3-venv git zip unzip \
  build-essential autoconf libtool pkg-config zlib1g-dev libncurses5-dev \
  libffi-dev libssl-dev libltdl-dev cmake libgl1-mesa-dev libgles2-mesa-dev
```

Create the build environment:

```bash
python3 -m venv ~/netguard-buildenv
source ~/netguard-buildenv/bin/activate
python -m pip install --upgrade pip
python -m pip install buildozer==1.6.0 cython==0.29.37
```

Place the project in the WSL Linux filesystem (recommended for Buildozer
performance), then build from its root:

```bash
cd ~/NetGuard
source ~/netguard-buildenv/bin/activate
buildozer android debug
```

The APK is written to `~/NetGuard/bin/`. The hook at
`android/file_provider_hook.py` adds the FileProvider declaration to the
generated application manifest; this provider is needed for Android PDF
open/share intents.

## Install and launch

Enable Developer options and USB debugging on the Android device, connect it,
and accept the debugging authorization prompt. From Windows PowerShell:

```powershell
adb devices -l
adb install -r D:\path\to\NetGuard\bin\netguard-1.0.0-arm64-v8a-debug.apk
adb shell am start -n org.netguard.netguard/org.kivy.android.PythonActivity
```

When building in WSL, ADB must be able to reach the Windows ADB server, or run
the commands from Windows PowerShell using the APK's Windows path. To capture
logs while reproducing a problem:

```powershell
adb logcat
```

## Permissions and runtime limitations

The current build declares `INTERNET`, `ACCESS_NETWORK_STATE`,
`ACCESS_WIFI_STATE`, `CHANGE_WIFI_STATE`, `ACCESS_FINE_LOCATION`,
`NEARBY_WIFI_DEVICES`, and `POST_NOTIFICATIONS`. Runtime requests are handled by
the app where required.

Android may limit SSID, BSSID, signal, frequency, scan, and RSN/PMF information
depending on OS version, permission state, and device policy. Firewalls and
client isolation also affect network visibility. NetGuard does not require root
access and does not disconnect devices.

Reports are stored in the app-specific external Documents directory under
`NetGuard`, with a private-storage fallback. No broad storage permission is
requested; opening or sharing a report requires a compatible viewer or share
target.

## Release signing

Keep the release keystore and passwords outside the project and source control.
For example, create a keystore in the home directory:

```bash
keytool -genkeypair -v -keystore ~/netguard-release.keystore \
  -alias netguard -keyalg RSA -keysize 2048 -validity 10000
```

Set the signing variables in the build shell and create a release build:

```bash
export P4A_RELEASE_KEYSTORE=~/netguard-release.keystore
export P4A_RELEASE_KEYSTORE_PASSWD='your-private-password'
export P4A_RELEASE_KEYALIAS_PASSWD='your-private-password'
export P4A_RELEASE_KEYALIAS=netguard
buildozer android release
```

Do not commit passwords, keystores, or signed release packages.
