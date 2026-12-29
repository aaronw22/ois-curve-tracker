#!/usr/bin/env bash
# Commit the given paths and push, failing the job if the push never lands.
# Usage: commit-push.sh <message> <path>...
set -euo pipefail

message=$1
shift

git config user.name 'Github Actions'
git config user.email 'actions@github.com'

git add -- "$@"
if git diff --cached --quiet; then
  echo "No changes to commit"
  exit 0
fi
git commit -m "$message"

# Autostash because later steps may have modified tracked files outside these paths
for attempt in 1 2 3 4 5; do
  if git pull --rebase --autostash origin "$GITHUB_REF_NAME" &&
     git push origin "HEAD:$GITHUB_REF_NAME"; then
    exit 0
  fi
  # A conflict leaves the rebase half-finished, which would break the next attempt
  git rebase --abort 2>/dev/null || true
  echo "Push attempt $attempt failed"
  sleep $((attempt * ${RETRY_DELAY:-5}))
done

echo "::error::Could not push '$message' to $GITHUB_REF_NAME"
exit 1
