#!/usr/bin/env python3
"""Static preflight checks for the School AI Android project (no Android SDK needed)."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
errors = []

def require(condition, message):
    if not condition:
        errors.append(message)

manifest_path = ROOT / "app/src/main/AndroidManifest.xml"
gradle_path = ROOT / "app/build.gradle"
activity_path = ROOT / "app/src/main/java/com/schoolai/app/MainActivity.kt"
workflow_path = ROOT / ".github/workflows/build-apk.yml"

for path in (manifest_path, gradle_path, activity_path, workflow_path,
             ROOT / "app/src/main/assets/index.html"):
    require(path.is_file(), f"Missing required file: {path.relative_to(ROOT)}")

if manifest_path.exists():
    try:
        tree = ET.parse(manifest_path)
        root = tree.getroot()
        android = "{http://schemas.android.com/apk/res/android}"
        permissions = {node.attrib.get(android + "name") for node in root.findall("uses-permission")}
        require("android.permission.INTERNET" in permissions, "INTERNET permission is missing")
        require("android.permission.CAMERA" not in permissions, "Unexpected CAMERA permission")
        require("android.permission.RECORD_AUDIO" not in permissions, "Unexpected RECORD_AUDIO permission")
        app = root.find("application")
        require(app is not None, "application element is missing")
        if app is not None:
            require(app.attrib.get(android + "usesCleartextTraffic") == "false",
                    "Cleartext traffic must remain disabled")
            activities = app.findall("activity")
            require(any(a.attrib.get(android + "name") == ".MainActivity" for a in activities),
                    "MainActivity is not declared")
    except ET.ParseError as exc:
        errors.append(f"AndroidManifest.xml is invalid: {exc}")

if gradle_path.exists():
    gradle = gradle_path.read_text(encoding="utf-8")
    require(bool(re.search(r"compileSdk\s+35\b", gradle)), "compileSdk must be 35")
    require(bool(re.search(r"minSdk\s+26\b", gradle)), "minSdk must be 26")
    require(bool(re.search(r"targetSdk\s+35\b", gradle)), "targetSdk must be 35")
    require(bool(re.search(r"versionCode\s+55\b", gradle)), "versionCode must be 55")
    require(bool(re.search(r"versionName\s+'0\.51\.4'", gradle)), "versionName must be 0.51.4")

if workflow_path.exists():
    workflow = workflow_path.read_text(encoding="utf-8")
    require("gradle/actions/setup-gradle@v4" in workflow, "Gradle setup step is missing")
    require("test -s app/build/outputs/apk/debug/app-debug.apk" in workflow,
            "Workflow must verify the APK artifact")
    require("actions/upload-artifact@v4" in workflow, "APK artifact upload step is missing")

if errors:
    print("PROJECT PREFLIGHT: FAILED")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print("PROJECT PREFLIGHT: PASS")
print(" - Android manifest is valid and network/permission policy is consistent")
print(" - SDK levels and app version are consistent")
print(" - Android build and APK artifact verification steps are present")
