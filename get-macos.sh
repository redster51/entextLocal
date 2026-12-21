#!/bin/bash
# Public entry point for both installs and updates. Only run a verified archive.
set -euo pipefail

# The release job fills this in. A source checkout can pass OWNER/REPO.
release_repository=''

latest_macos_tag() {
    local repository="$1" page=1 index tag json="$temp/releases.json"
    while :; do
        curl -fsSL --proto '=https' --retry 3 \
            "https://api.github.com/repos/$repository/releases?per_page=100&page=$page" -o "$json" || return 1
        index=0
        while tag="$(plutil -extract "$index.tag_name" raw "$json" 2>/dev/null)"; do
            if [[ "$tag" =~ ^macos-v[0-9]+\.[0-9]+\.[0-9]+$ ]] &&
               [[ "$(plutil -extract "$index.draft" raw "$json")" == false ]] &&
               [[ "$(plutil -extract "$index.prerelease" raw "$json")" == false ]]; then
                printf '%s\n' "$tag"
            fi
            index=$((index + 1))
        done
        [[ "$index" -eq 100 ]] || break
        page=$((page + 1))
    done
}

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

    local repository="${1:-$release_repository}" base name expected actual tag
    [[ "$repository" =~ ^[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+$ ]] || {
        echo "Run the installer from a Mac release, or pass OWNER/REPO." >&2
        return 1
    }
    temp="$(mktemp -d "${TMPDIR:-/tmp}/entext-download.XXXXXXXX")"
    trap 'rm -rf -- "$temp"' EXIT
    trap 'exit 1' HUP INT TERM
    tag="$(latest_macos_tag "$repository" | sort -V | tail -1)"
    [[ -n "$tag" ]] || { echo "No stable Mac release in $repository." >&2; return 1; }
    base="https://github.com/$repository/releases/download/$tag"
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

install_latest "$@"
