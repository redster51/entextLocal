#!/bin/bash
# Only manual releases can reach this job, after both Mac packages pass.
set -euo pipefail

[[ "$GITHUB_EVENT_NAME" == workflow_dispatch ]] || exit 1
[[ "$DRY_RUN" == true || "$DRY_RUN" == false ]] || exit 1
version="$(python3 .github/scripts/version.py)"
[[ "$version" == "$VERSION" && "$(git rev-parse HEAD)" == "$CANDIDATE" ]] || exit 1
tag="macos-v$version"
repo="repos/$GH_REPO"
head="$(gh api "$repo/branches/$BRANCH" --jq .commit.sha)"
if [[ "$head" != "$BASE" && "$head" != "$CANDIDATE" ]]; then
    echo "$BRANCH has moved. Start a new release from its current tip."
    exit 1
fi

# Only stable macOS releases participate in version comparison. A repository
# may have no releases yet, or a separate set of cross-platform v* releases.
tags="$(gh api --paginate "$repo/releases?per_page=100" \
    --jq '.[] | select(.draft == false and .prerelease == false) | .tag_name')"
latest="$(printf '%s\n' "$tags" | sed -nE 's/^macos-v([0-9]+\.[0-9]+\.[0-9]+)$/\1/p' | sort -V | tail -1)"
if [[ -n "$latest" && "$(printf '%s\n' "$latest" "$version" | sort -V | tail -1)" == "$latest" ]]; then
    echo "Version $version must be newer than $latest."
    exit 1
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

if [[ "$DRY_RUN" == true ]]; then
    echo "Preview of $tag on $BRANCH passed. No version, tag or release was published." | tee -a "$GITHUB_STEP_SUMMARY"
    exit 0
fi
# A normal fast-forward push refuses concurrent changes. A retry of just
# this job can resume after the version commit was successfully pushed.
if [[ "$head" == "$BASE" ]]; then
    gh auth setup-git
    git push origin "$CANDIDATE:refs/heads/$BRANCH"
fi
gh release create "$tag" --target "$CANDIDATE" --latest="$make_latest" --title "EnText $version for macOS" \
    --notes-file notes.md release/get-macos.sh release/SHA256SUMS release/*.zip
