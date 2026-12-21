#!/bin/bash
# Run with bash install-macos.sh from the checkout or the extracted Mac package.
set -euo pipefail

fail() { printf 'EnText: %s\n' "$*" >&2; exit 1; }
[[ "$(uname -s)" == Darwin ]] || fail "This installer requires macOS."
[[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ]] || fail "EnText requires macOS 14 or newer."
root="$(cd "$(dirname "$0")" && pwd -P)"
applications="$HOME/Applications"
target="$applications/EnText.app"
identifier=org.entextlocal.EnText
bundle_id() { /usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$1/Contents/Info.plist" 2>/dev/null; }
check_destination() {
    [[ ! -L "$target" ]] || fail "Refusing to overwrite a symbolic link at $target."
    if [[ -e "$target" ]]; then
        [[ "$(bundle_id "$target")" == "$identifier" ]] || fail "Another application occupies $target."
        if pgrep -u "$(id -u)" -x EnText >/dev/null; then
            fail "Quit EnText before updating it."
        elif [[ $? -ne 1 ]]; then
            fail "Could not check whether EnText is running."
        fi
    fi
}

case "${1:-}" in
    "") check_destination ;;
    --package) [[ -f "$root/macos.spec" ]] || fail "Packaging requires a source checkout." ;;
    *) fail "Usage: bash install-macos.sh [--package]" ;;
esac
scratch="$(mktemp -d "${TMPDIR:-/tmp}/entext.XXXXXXXX")"
stage=
cleanup() {
    if [[ -n "$stage" ]]; then
        if [[ -d "$stage/previous.app" && ! -e "$target" ]]; then
            mv "$stage/previous.app" "$target" || {
                printf 'Your previous app is in %s\n' "$stage/previous.app" >&2
                return 1
            }
        fi
        rm -rf -- "$stage"
    fi
    rm -rf -- "$scratch"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# Bootstrap a private Python if the Mac has no Python 3.13 on PATH.
# Extract only the uv binary from its verified PyPI wheel.
install_build_tools() {
    local wheel hash
    case "$(uname -m)" in
        arm64)
            wheel=4f/b6/53273f03693939d28b735d44d37dadd578187efefab8f91e1b3fdfb5dbfe/uv-0.14.0-py3-none-macosx_11_0_arm64.whl
            hash=facb765f1064d5831935155ff350e181a691aeb57671edac3df03e4fc19c43ee ;;
        x86_64)
            wheel=cc/44/25800c67dc2bfc113b878c51d46efb9de2db785315106197530caa393fdf/uv-0.14.0-py3-none-macosx_10_12_x86_64.whl
            hash=278b26679b8213678e50c675d44fe374086ae4451c10503021fba1745af1317f ;;
        *) fail "Unsupported CPU." ;;
    esac
    curl -fsSL --proto '=https' --retry 3 "https://files.pythonhosted.org/packages/$wheel" -o "$scratch/uv.whl"
    [[ "$(shasum -a 256 "$scratch/uv.whl" | cut -d' ' -f1)" == "$hash" ]] || fail "uv checksum mismatch."
    unzip -p "$scratch/uv.whl" '*/scripts/uv' > "$scratch/uv"
    chmod 700 "$scratch/uv"
    UV_PYTHON_INSTALL_DIR="$scratch/python" "$scratch/uv" venv --no-config --managed-python --python 3.13 --seed "$scratch/venv"
}

if [[ -f "$root/macos.spec" && -f "$root/main.py" ]]; then
    echo "Building EnText for $(uname -m)…"
    cd "$root"
    if command -v python3.13 >/dev/null; then
        python3.13 -m venv "$scratch/venv"
    else
        install_build_tools
    fi
    python="$scratch/venv/bin/python"
    "$python" -m pip install --disable-pip-version-check --timeout 120 --only-binary=:all: \
        -r requirements.txt pyinstaller==6.22.3
    "$python" -m pip check
    PYINSTALLER_CONFIG_DIR="$scratch/cache" "$python" -m PyInstaller --log-level WARN \
        --workpath "$scratch/build" --distpath "$scratch/dist" macos.spec
    source_app="$scratch/dist/EnText.app"
else
    source_app="$root/EnText.app"
fi

[[ -x "$source_app/Contents/MacOS/EnText" ]] || fail "Missing EnText.app or project source."
[[ "$(bundle_id "$source_app")" == "$identifier" ]] || fail "Unexpected application identifier."
file "$source_app/Contents/MacOS/EnText" | grep -q "$(uname -m)" || fail "Choose a build for $(uname -m)."
if [[ "${1:-}" == --package ]]; then
    # Keep release assets separate from installed apps and working sessions.
    codesign --verify --deep --strict "$source_app"
    name="EnText-macOS-$(uname -m)"
    output="$root/dist/release"
    mkdir -p "$scratch/$name" "$output"
    ditto "$source_app" "$scratch/$name/EnText.app"
    cp install-macos.sh README.md "$scratch/$name/"
    ditto -c -k --norsrc --keepParent "$scratch/$name" "$output/$name.zip"
    git archive --format=zip --prefix=EnText-source/ -o "$output/EnText-source.zip" HEAD
    cp get-macos.sh "$output/"
    cd "$output"
    shasum -a 256 "$name.zip" EnText-source.zip > SHA256SUMS
    printf 'Release assets in %s\n' "$output"
    exit 0
fi
mkdir -p "$applications"
stage="$(mktemp -d "$applications/.entext.XXXXXXXX")"
ditto "$source_app" "$stage/EnText.app"
codesign --verify --deep --strict "$stage/EnText.app"
check_destination
if [[ -e "$target" ]]; then
    mv "$target" "$stage/previous.app"
fi
mv "$stage/EnText.app" "$target"
printf 'Installed %s\n' "$target"
