#!/bin/bash
# Keep the release commit local until both native builds have passed.
set -euo pipefail

base="$(git rev-parse HEAD)"
version="$(python3 .github/scripts/version.py "$BUMP")"
if [[ "$GITHUB_EVENT_NAME" == workflow_dispatch ]]; then
    [[ -n "$BUMP" ]] || exit 1
    if [[ "$GITHUB_RUN_ATTEMPT" != 1 ]]; then
        echo 'To avoid another version bump, retry only failed jobs or start a new release.'
        exit 1
    fi
    printf '%s\n' "$version" > VERSION
    git add -- VERSION
    git -c user.name='github-actions[bot]' \
        -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
        commit -m "Release $version" -- VERSION
    git bundle create "$RUNNER_TEMP/candidate.bundle" HEAD "^$base"
fi
{
    echo "base=$base"
    echo "commit=$(git rev-parse HEAD)"
    echo "version=$version"
    echo "branch=$BRANCH"
} >> "$GITHUB_OUTPUT"
echo "Building $version from $BRANCH" | tee -a "$GITHUB_STEP_SUMMARY"
