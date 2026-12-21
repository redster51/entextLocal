#!/bin/bash
# Test publication entirely offline. No GitHub token is passed to this step.
set -euo pipefail
root="$PWD"
temp="$(mktemp -d "${TMPDIR:-/tmp}/entext-release-test.XXXXXXXX")"
trap 'rm -rf -- "$temp"' EXIT
cd "$temp"
mkdir -p packages/macos-arm64 release
export GH_REPO=owner/project GITHUB_REF_NAME=qt GITHUB_SERVER_URL=https://github.com
export GITHUB_SHA=tip BEFORE_SHA=old GITHUB_STEP_SUMMARY="$temp/summary"
export head=tip tags='' blob='' existing=''
gh() {
    case "$1 $2" in
        "api repos/$GH_REPO/branches/$GITHUB_REF_NAME") echo "$head" ;;
        "api --paginate") test "$3" = "repos/$GH_REPO/releases?per_page=100" || return 1; echo "$tags" ;;
        "api repos/$GH_REPO/contents?ref=old") echo "$blob" ;;
        "api repos/$GH_REPO/git/blobs/spec") echo '    version="0.1.0",' ;;
        "api repos/$GH_REPO/git/matching-refs/tags/"*) echo "$existing" ;;
        "release create") echo "$@" > request ;;
        *) echo "Unexpected command: $*" >&2; return 1 ;;
    esac
}
export -f gh
check() {
    cp "$root/get-macos.sh" release/
    echo "$1" > packages/macos-arm64/version-arm64
    bash "$root/.github/scripts/publish-macos.sh"
}

check 0.1.0                           # First merge
blob=spec
check 0.1.0                           # Ordinary push before the first release
head=old check 0.1.1                  # Superseded push
tags=macos-v0.1.0 check 0.1.0         # Same version
tags=macos-v0.2.0 check 0.1.1         # Downgrade
if existing=refs/tags/macos-v0.1.1 check 0.1.1; then exit 1; fi
test ! -e request

check 0.1.1
grep -Fq 'release create macos-v0.1.1 --target tip --latest=true' request
grep -Fq "release_repository='owner/project'" release/get-macos.sh
grep -Fq 'https://github.com/owner/project/releases/download/macos-v0.1.1/get-macos.sh' notes.md
if grep -Fq 'Changes since' notes.md; then exit 1; fi

GITHUB_REF_NAME=main tags=$'v3.0.0\nmacos-v0.1.9\nmacos-v0.1.5' check 0.1.10
grep -Fq 'release create macos-v0.1.10 --target tip --latest=false' request
grep -Fq 'compare/macos-v0.1.9...macos-v0.1.10' notes.md
echo 'Mac release decisions passed.'
