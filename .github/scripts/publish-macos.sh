#!/bin/bash
# Called only from the push workflow, after both Mac packages have been verified.
set -euo pipefail

skip() {
    echo "$1" | tee -a "$GITHUB_STEP_SUMMARY"
    exit 0
}

number='(0|[1-9][0-9]*)'
semver="^$number\.$number\.$number$"
version="$(cat packages/macos-arm64/version-arm64)"
[[ "$version" =~ $semver ]] || { echo "Invalid bundle version"; exit 1; }
tag="macos-v$version"
repo="repos/$GH_REPO"
head="$(gh api "$repo/branches/$GITHUB_REF_NAME" --jq .commit.sha)"
[[ "$head" == "$GITHUB_SHA" ]] || skip "Skipping $tag. $GITHUB_REF_NAME has moved."

# Only stable macOS releases participate in version comparison. A repository
# may have no releases yet, or a separate set of cross-platform v* releases.
tags="$(gh api --paginate "$repo/releases?per_page=100" \
    --jq '.[] | select(.draft == false and .prerelease == false) | .tag_name')"
latest="$(printf '%s\n' "$tags" | sed -nE 's/^macos-v([0-9]+\.[0-9]+\.[0-9]+)$/\1/p' | sort -V | tail -1)"
if [[ -z "$latest" ]]; then
    # Importing the workflow and macos.spec sets a baseline, not a release.
    [[ "$BEFORE_SHA" != 0000000000000000000000000000000000000000 ]] || skip "First push of $GITHUB_REF_NAME."
    blob="$(gh api "$repo/contents?ref=$BEFORE_SHA" --jq '.[] | select(.name == "macos.spec") | .sha')"
    [[ -n "$blob" ]] || skip "Initial import of macos.spec. Bump the version to publish."
    previous="$(gh api "$repo/git/blobs/$blob" --jq '.content | @base64d' |
        sed -nE 's/^[[:space:]]*version[[:space:]]*=[[:space:]]*"([0-9.]+)".*/\1/p')"
    [[ "$previous" =~ $semver ]] || { echo "Cannot read the previous macos.spec version"; exit 1; }
else
    previous="$latest"
fi
if [[ "$(printf '%s\n' "$previous" "$version" | sort -V | tail -1)" == "$previous" ]]; then
    skip "Skipping $tag. The current macOS version is $previous."
fi

refs="$(gh api "$repo/git/matching-refs/tags/$tag" --jq '.[].ref')"
if grep -Fxq "refs/tags/$tag" <<< "$refs"; then
    echo "Tag $tag already exists. Inspect it before publishing."
    exit 1
fi

# Bind this copy to the publishing repository, even when piped into bash.
sed "s|^release_repository=''$|release_repository='$GH_REPO'|" release/get-macos.sh > installer.tmp
mv installer.tmp release/get-macos.sh
grep -Fxq "release_repository='$GH_REPO'" release/get-macos.sh
bash -n release/get-macos.sh
url="$GITHUB_SERVER_URL/$GH_REPO"
# Leave the repository-wide Latest link to the desktop release if one exists.
make_latest=true
if [[ -n "$tags" ]] && grep -Evq '^macos-v[0-9]+\.[0-9]+\.[0-9]+$' <<< "$tags"; then
    make_latest=false
fi
cat > notes.md <<NOTES
For macOS 14 or newer on Apple Silicon and Intel. Quit EnText, then install or update in Terminal.

\`\`\`bash
curl -fsSL $url/releases/download/$tag/get-macos.sh | /bin/bash
\`\`\`

This command finds the newest stable Mac release in $GH_REPO, even when other platforms release separately.
Open \`~/Applications/EnText.app\`. Updates preserve the saved session.
For offline installation, extract the ZIP for your CPU and run \`bash install-macos.sh\` inside it.
The apps are ad hoc signed and have not been notarized by Apple.
NOTES
if [[ -n "$latest" ]]; then
    printf '\n[Changes since macos-v%s](%s/compare/macos-v%s...%s)\n' "$latest" "$url" "$latest" "$tag" >> notes.md
fi

gh release create "$tag" --target "$GITHUB_SHA" --latest="$make_latest" --title "EnText $version for macOS" \
    --notes-file notes.md release/get-macos.sh release/SHA256SUMS release/*.zip
