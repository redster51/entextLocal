#!/bin/bash
# Test the distributable archive with an isolated home, including paths with spaces.
set -euo pipefail
arch="$(uname -m)"
name="EnText-macOS-$arch"
cd dist/release
shasum -a 256 -c SHA256SUMS
temp="$(mktemp -d "${TMPDIR:-/tmp}/entext-ci.XXXXXXXX")"
trap 'rm -rf -- "$temp"' EXIT
export HOME="$temp/Test User"
session="$HOME/Library/Application Support/EnText/state.json"
mkdir -p "$(dirname "$session")"
printf '%s\n' '{"language":"en","text":"Hello world."}' > "$temp/before"
cp "$temp/before" "$session"

ditto -x -k "$name.zip" "$temp"
bash "$temp/$name/install-macos.sh"
cmp "$temp/before" "$session"
app="$HOME/Applications/EnText.app"
codesign --verify --deep --strict "$app"
frameworks="$app/Contents/Frameworks"
test -f "$frameworks/resources/dicts/eng-rus/eng-rus.index"
test -f "$frameworks/PySide6/Qt/plugins/texttospeech/libqtexttospeech_speechdarwin.dylib"
plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist" > "version-$arch"
test "$(cat "version-$arch")" = "$(cat ../../VERSION)"
cmp ../../VERSION "$frameworks/VERSION"
test "$(unzip -p EnText-source.zip EnText-source/VERSION)" = "$(cat ../../VERSION)"

# Run the packaged executable, not the source tree, and verify QML actually loads.
cd "$temp"
python3 - "$app/Contents/MacOS/EnText" <<'PY'
import os
from pathlib import Path
import subprocess
import sys

env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QML_IMPORT_TRACE="1")
log = Path("startup.log")
with log.open("w") as stream:
    proc = subprocess.Popen([sys.argv[1]], env=env, stdout=stream, stderr=stream)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.terminate()
        proc.wait(timeout=10)
        startup = log.read_text(errors="replace")
        errors = ("Traceback", "ReferenceError", "TypeError", "QQmlApplicationEngine failed", "is not installed")
        if "Main.qml" in startup and not any(error in startup for error in errors):
            print("Packaged EnText loaded Main.qml and stayed running.")
            sys.exit(0)
    print(log.read_text(errors="replace")[-4000:], file=sys.stderr)
    sys.exit("EnText startup check failed.")
PY
