# KYBER.spec -- PyInstaller macOS build spec (one-folder -> KYBER.app bundle).
#
#   Build:  pyinstaller KYBER.spec --noconfirm
#   (or use ./build_mac.sh)
#
# One-folder inside a .app bundle is deliberate: near-instant startup (no
# per-launch re-extraction), avoids the one-file "different _MEIPASS per
# subprocess" trap that breaks file-based worker handshakes, and matches
# standard macOS app bundle layout.

import os
from PyInstaller.utils.hooks import (
    collect_submodules,
    collect_data_files,
    collect_dynamic_libs,
)

# Read single-source version from VERSION
_version_path = os.path.join(os.path.dirname(os.path.abspath(SPEC)), "VERSION")
try:
    with open(_version_path, encoding="utf-8") as _f:
        APP_VERSION = _f.read().strip()
except Exception:
    APP_VERSION = "0.0.0"

# --- read-only data bundled into the app (loaded via sys._MEIPASS) ---
datas = [
    ("sound_discovery_ui.html", "."),
    ("kyber_provision_page.html", "."),
    ("VERSION", "."),                          # single-source app version
    ("default_maps/*.json", "default_maps"),   # seed personalities on first run
]
datas += collect_data_files("faster_whisper")
datas += collect_data_files("sounddevice")
datas += collect_data_files("webview")          # pywebview runtime assets

# --- native libraries PyInstaller won't find on its own ---
binaries = []
binaries += collect_dynamic_libs("sounddevice")  # PortAudio dylib
binaries += collect_dynamic_libs("ctranslate2")  # whisper inference backend

# --- dynamically-imported modules PyInstaller's static analysis misses ---
hiddenimports = []
hiddenimports += collect_submodules("bleak")           # corebluetooth backend is dynamic
hiddenimports += collect_submodules("faster_whisper")
hiddenimports += collect_submodules("ctranslate2")
hiddenimports += collect_submodules("droiddepot")
hiddenimports += collect_submodules("dbeacon")
hiddenimports += collect_submodules("huggingface_hub")  # whisper model fetch
hiddenimports += [
    "bleak.backends.corebluetooth",
    "ble_compat",
    "webview",
    "webview.platforms.cocoa",
    "objc",
    "AppKit",
    "Foundation",
    "CoreBluetooth",
    "WebKit",
    "PyObjCTools",
    "PyObjCTools.AppHelper",
]

block_cipher = None

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KYBER",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,            # menu bar app -- no Terminal window
    disable_windowed_traceback=False,
    icon="kyber.icns",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="KYBER",
)

app = BUNDLE(
    coll,
    name="KYBER.app",
    icon="kyber.icns",
    bundle_identifier="com.kyber.mac",
    info_plist={
        "CFBundleName": "KYBER",
        "CFBundleDisplayName": "KYBER",
        "CFBundleShortVersionString": APP_VERSION,
        "CFBundleVersion": APP_VERSION,
        "NSMicrophoneUsageDescription": (
            "KYBER needs microphone access to listen and converse with your "
            "Droid Depot droid."
        ),
        "NSBluetoothAlwaysUsageDescription": (
            "KYBER needs Bluetooth access to discover, connect to, and control "
            "your Droid Depot droid."
        ),
        "LSMinimumSystemVersion": "13.0",
        "NSHighResolutionCapable": True,
    },
)
