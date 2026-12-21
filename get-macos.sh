#!/bin/bash
# Public entry point for both installs and updates. Only run a verified archive.
set -euo pipefail

install_latest() {
    [[ "$(uname -s)" == Darwin ]] || { echo "macOS is required." >&2; return 1; }
    [[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ]] || {
        echo "EnText requires macOS 14 or newer." >&2
        return 1
    }
    if [[ -d "$HOME/Applications/EnText.app" ]] && pgrep -u "$(id -u)" -x EnText >/dev/null; then
        echo "Quit EnText before updating it." >&2
        return 1
    fi

    local base name expected actual
    base=https://github.com/redster51/entextLocal/releases/latest/download
    temp="$(mktemp -d "${TMPDIR:-/tmp}/entext-download.XXXXXXXX")"
    trap 'rm -rf -- "$temp"' EXIT
    trap 'exit 1' HUP INT TERM
    curl -fsSL --proto '=https' --retry 3 "$base/SHA256SUMS" -o "$temp/SHA256SUMS"
    name="EnText-macOS-$(uname -m)"
    if ! grep -Fq "  $name.zip" "$temp/SHA256SUMS"; then
        echo "No binary for $(uname -m). Building this release from source."
        name=EnText-source
    fi
    expected="$(awk -v file="$name.zip" '$2 == file { print $1 }' "$temp/SHA256SUMS")"
    [[ "$expected" =~ ^[0-9a-f]{64}$ ]] || { echo "Missing checksum." >&2; return 1; }
    echo "Downloading $name.zip…"
    curl -fSL --proto '=https' --retry 3 "$base/$name.zip" -o "$temp/app.zip"
    actual="$(shasum -a 256 "$temp/app.zip" | cut -d' ' -f1)"
    [[ "$actual" == "$expected" ]] || { echo "Archive checksum mismatch." >&2; return 1; }
    ditto -x -k "$temp/app.zip" "$temp/unpacked"
    /bin/bash "$temp/unpacked/$name/install-macos.sh"
}

install_latest
