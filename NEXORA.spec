# -*- mode: python ; coding: utf-8 -*-
"""Construction PyInstaller de l'application de bureau NEXORA.

Le paquet contient l'interface, les ressources pédagogiques et le moteur
Python. Il ne contient jamais .env ni le dossier docs/ : les clés sont saisies
par chaque utilisateur et restent dans son dossier de données personnel.
"""

from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules


ROOT = Path(SPECPATH).resolve()
EST_MAC = sys.platform == "darwin"
EST_WINDOWS = sys.platform == "win32"

donnees = [
    (str(ROOT / "web"), "web"),
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "documents"), "documents"),
    (str(ROOT / "hints.json"), "."),
]

imports_cachees = collect_submodules("uvicorn")
if EST_MAC:
    imports_cachees += ["webview.platforms.cocoa"]
elif EST_WINDOWS:
    imports_cachees += [
        "webview.platforms.winforms",
        "webview.platforms.edgechromium",
        "webview.platforms.mshtml",
        "clr",
        "clr_loader",
        "pythonnet",
    ]
    donnees += collect_data_files("pythonnet")
else:
    imports_cachees += ["webview.platforms.gtk"]

donnees += collect_data_files("webview", subdir="js")

icon = ROOT / "assets" / ("nexora.icns" if EST_MAC else "nexora.ico")

a = Analysis(
    [str(ROOT / "desktop.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=donnees,
    hiddenimports=imports_cachees,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["gradio", "tkinter", "matplotlib", "IPython", "notebook"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NEXORA",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="NEXORA",
)

if EST_MAC:
    app = BUNDLE(
        coll,
        name="NEXORA.app",
        icon=str(icon),
        bundle_identifier="com.nexora.mentor",
        version="1.0.0",
        info_plist={
            "CFBundleDisplayName": "NEXORA",
            "CFBundleName": "NEXORA",
            "CFBundleDevelopmentRegion": "fr",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "LSApplicationCategoryType": "public.app-category.education",
            "NSHighResolutionCapable": True,
            "NSMicrophoneUsageDescription": (
                "NEXORA utilise le microphone pour dicter vos énoncés et vos réponses. "
                "L'audio est transcrit par Groq uniquement quand vous lancez la dictée."
            ),
            "NSAppTransportSecurity": {
                "NSAllowsLocalNetworking": True,
            },
        },
    )
