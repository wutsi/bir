#!/usr/bin/env bash
# Remove a shipped story's worktree and local branch, never by force, then prove both are gone.
#
# Usage, from the main worktree (never from inside the story's):
#   story-cleanup.sh <branch>
#
# Exits 0 when no worktree holds the branch and the branch no longer exists (already gone included), 2 when the
# story's worktree is dirty or will not remove cleanly (it is kept), 3 when the branch survives its deletion, 4 when
# run from a worktree other than the main one.
set -euo pipefail

branch="${1:-}"
[ -n "$branch" ] || { echo "usage: story-cleanup.sh <branch>" >&2; exit 1; }

main="$(git worktree list --porcelain | sed -n '1s/^worktree //p')"
here="$(git rev-parse --show-toplevel)"
if [ "$(cd "$main" && pwd -P)" != "$(cd "$here" && pwd -P)" ]; then
  echo "story-cleanup: run from the main worktree ($main), not $here" >&2
  exit 4
fi

holder() {
  git worktree list --porcelain | awk -v ref="refs/heads/$branch" '
    /^worktree / { dir = substr($0, 10) }
    $0 == "branch " ref { print dir }'
}

dir="$(holder)"
if [ -n "$dir" ]; then
  if [ -d "$dir" ]; then
    if [ -n "$(git -C "$dir" status --porcelain)" ]; then
      echo "story-cleanup: $dir has uncommitted changes; it is kept" >&2
      git -C "$dir" status --short >&2
      exit 2
    fi
    git worktree remove "$dir" || { echo "story-cleanup: $dir will not remove cleanly; it is kept" >&2; exit 2; }
  else
    git worktree prune
  fi
fi

if [ -n "$(git branch --list "$branch")" ]; then
  git branch -D "$branch" >/dev/null || true
fi

if [ -n "$(git branch --list "$branch")" ] || [ -n "$(holder)" ]; then
  echo "story-cleanup: $branch survives; worktree: $(holder || true)" >&2
  exit 3
fi
echo "removed ${dir:-no worktree} and $branch"
