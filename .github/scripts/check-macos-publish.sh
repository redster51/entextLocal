#!/bin/bash
# Test version changes and publication against a temporary Git repository.
set -euo pipefail
root="$PWD"
temp="$(mktemp -d "${TMPDIR:-/tmp}/entext-release-test.XXXXXXXX")"
trap 'rm -rf -- "$temp"' EXIT
cd "$temp"
git init -q --bare remote.git
git init -q -b qt project
cd project
git remote add origin "$temp/remote.git"
mkdir -p .github/scripts release
cp "$root/.github/scripts/version.py" .github/scripts/
echo 0.1.9 > VERSION
git add VERSION
git -c user.name=test -c user.email=test@example.com commit -qm base
git push -q origin qt
base="$(git rev-parse HEAD)"
export BASE="$base" BRANCH=qt GITHUB_RUN_ATTEMPT=1 RUNNER_TEMP="$temp"
export GH_REPO=owner/project GITHUB_EVENT_NAME=workflow_dispatch GITHUB_SERVER_URL=https://github.com
export GITHUB_OUTPUT="$temp/output" GITHUB_STEP_SUMMARY="$temp/summary" BUMP=Patch
export head="$base" tags='' existing='' DRY_RUN=false
test "$(python3 .github/scripts/version.py Patch)" = 0.1.10
test "$(python3 .github/scripts/version.py Minor)" = 0.2.0
test "$(python3 .github/scripts/version.py Major)" = 1.0.0
bash "$root/.github/scripts/prepare-release.sh"
export VERSION=0.1.10
CANDIDATE="$(git rev-parse HEAD)"
export CANDIDATE
# Never contact GitHub. All real pushes in this test go to remote.git above.
gh() {
    case "$1 $2" in
        "api repos/$GH_REPO/branches/$BRANCH") echo "$head" ;;
        "api --paginate") test "$3" = "repos/$GH_REPO/releases?per_page=100" || return 1; echo "$tags" ;;
        "api repos/$GH_REPO/git/matching-refs/tags/"*) echo "$existing" ;;
        "auth setup-git") return 0 ;;
        "release create") echo "$@" > request ;;
        *) echo "Unexpected command: $*" >&2; return 1 ;;
    esac
}
export -f gh
check() {
    cp "$root/get-macos.sh" release/
    bash "$root/.github/scripts/publish-macos.sh"
}

if GITHUB_EVENT_NAME=push check; then exit 1; fi
if head=moved check; then exit 1; fi
if tags=macos-v0.1.10 check; then exit 1; fi
if tags=macos-v0.2.0 check; then exit 1; fi
if existing=refs/tags/macos-v0.1.10 check; then exit 1; fi
DRY_RUN=true check
test ! -e request
test "$(git --git-dir="$temp/remote.git" rev-parse qt)" = "$BASE"

check
test "$(git --git-dir="$temp/remote.git" rev-parse qt)" = "$CANDIDATE"
grep -Fq "release create macos-v0.1.10 --target $CANDIDATE --latest=true" request
grep -Fq "release_repository='owner/project'" release/get-macos.sh
grep -Fq 'https://github.com/owner/project/releases/download/macos-v0.1.10/get-macos.sh' notes.md
if grep -Fq 'Changes since' notes.md; then exit 1; fi
head="$CANDIDATE" tags=$'v3.0.0\nmacos-v0.1.9\nmacos-v0.1.5' check
grep -Fq "release create macos-v0.1.10 --target $CANDIDATE --latest=false" request
grep -Fq 'compare/macos-v0.1.9...macos-v0.1.10' notes.md
echo 'Version and release decisions passed.'
