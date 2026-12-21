#!/bin/bash
# Exercise the installer against a local GitHub fixture, without touching an app.
set -euo pipefail
fixture="$(mktemp -d "${TMPDIR:-/tmp}/entext-discovery.XXXXXXXX")"
trap 'rm -rf -- "$fixture"' EXIT
export fixture HOME="$fixture/home"
mkdir -p "$fixture/EnText-macOS-$(uname -m)"
printf 'echo installed > "$fixture/result"\n' > "$fixture/EnText-macOS-$(uname -m)/install-macos.sh"
(
    cd "$fixture"
    name="EnText-macOS-$(uname -m)"
    ditto -c -k --keepParent "$name" "$name.zip"
    shasum -a 256 "$name.zip" > SHA256SUMS
)
cat > "$fixture/releases.json" <<'JSON'
[
  {"tag_name":"v9.0.0","draft":false,"prerelease":false},
  {"tag_name":"macos-v2.0.0","draft":true,"prerelease":false},
  {"tag_name":"macos-v1.2.0","draft":false,"prerelease":true},
  {"tag_name":"macos-v1.0.10","draft":false,"prerelease":false},
  {"tag_name":"macos-v1.0.9","draft":false,"prerelease":false}
]
JSON
curl() {
    local url='' destination=''
    while [[ $# -gt 0 ]]; do
        case "$1" in
            https://*) url="$1" ;;
            -o) shift; destination="$1" ;;
        esac
        shift
    done
    case "$url" in
        'https://api.github.com/repos/owner/project/releases?per_page=100&page=1')
            cp "$fixture/releases.json" "$destination" ;;
        https://github.com/owner/project/releases/download/macos-v1.0.10/*)
            cp "$fixture/${url##*/}" "$destination" ;;
        *) echo "Unexpected request $url" >&2; return 1 ;;
    esac
}
export -f curl
bash get-macos.sh owner/project
test -f "$fixture/result"
echo '[]' > "$fixture/releases.json"
if bash get-macos.sh owner/project; then exit 1; fi
echo 'Mac release discovery passed.'
