#!/bin/bash
# Both runners and the publisher must use the exact same candidate commit.
set -euo pipefail
base="$(git rev-parse HEAD)"
git bundle unbundle "$1"
test "$(git rev-parse "$CANDIDATE^")" = "$base"
test "$(git diff --name-only "$base" "$CANDIDATE")" = VERSION
git checkout --detach "$CANDIDATE"
test "$(python3 .github/scripts/version.py)" = "$VERSION"
