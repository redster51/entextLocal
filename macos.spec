# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

if sys.platform != "darwin":
    raise SystemExit("Build EnText.app on macOS.")

a = Analysis(
    ["main.py"],
    datas=[
        ("VERSION", "."),
        ("resources/dicts", "resources/dicts"),
        ("app/ui/qml", "app/ui/qml"),
        *collect_data_files("lemminflect"),
        *collect_data_files("simplemma"),
    ],
    hiddenimports=["numpy.core.multiarray"],
    excludes=["pyttsx3", "pythoncom"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="EnText", console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="EnText")
app = BUNDLE(
    coll,
    name="EnText.app",
    version=(Path(SPECPATH) / "VERSION").read_text(encoding="ascii").strip(),
    bundle_identifier="org.entextlocal.EnText",
    info_plist={
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "14.0",
    },
)
