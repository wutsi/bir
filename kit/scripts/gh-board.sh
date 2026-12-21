#!/usr/bin/env bash
# Board snapshot cache for the agent workflow. See ~/.bir/kit/references/github-api-budget.md.
#
# GitHub Projects v2 is GraphQL-only and every agent shares one 5000-points/hour budget, so the board is read once per
# run and reused from this cache, not re-resolved by each agent or phase (GHB-1).
#
# Usage:
#   gh-board.sh snapshot <project-title> [--refresh]   # write the cache, print its path
#   gh-board.sh item <story-id>                        # {item_id, status, title}
#   gh-board.sh status <story-id>                      # the status name only
#   gh-board.sh ids                                    # project id, Status field id, option ids
#   gh-board.sh set-status <story-id> <status-name>    # move the card, then clear the cache (GHB-5, GHB-6); the ids
#                                                      # stay, so the next write needs no snapshot
#   gh-board.sh rate                                   # GraphQL worst of 3 samples and REST points, with resets
#   gh-board.sh clear                                  # invalidate after a board write
#
# set-status exits 0 when the card moved or was already there, 1 on another error, 3 when the story is not on the board
# after one refresh, 4 when the board has no such status, 5 when a rate limit held after one wait and one retry (GHB-3).
set -euo pipefail

TTL_MIN="${BOARD_TTL_MIN:-10}"

die() {
  printf 'gh-board: %s\n' "$*" >&2
  exit 1
}

cache_path() {
  printf '%s/agent-board.json\n' "$(git rev-parse --path-format=absolute --git-common-dir)"
}

# The ids of the last snapshot (project, Status field, options, items), kept after a board write clears the cache: they
# do not change when a card moves, so a second write needs no new snapshot. Never read a status from it.
ids_path() {
  printf '%s/agent-board.ids.json\n' "$(git rev-parse --path-format=absolute --git-common-dir)"
}

is_fresh() {
  local cache
  cache="$(cache_path)"
  [ -f "$cache" ] || return 1
  [ "$TTL_MIN" -eq 0 ] && return 1
  [ -n "$(find "$cache" -mmin "-$TTL_MIN" 2>/dev/null)" ]
}

resolve_numbers() {
  local json="$1" title="$2"
  jq -r --arg title "$title" '.projects[] | select(.title == $title) | .number' <<<"$json"
}

snapshot() {
  local title="${1:-}" force="${2:-}"
  [ -n "$title" ] || die "usage: gh-board.sh snapshot <project-title> [--refresh]"
  local cache
  cache="$(cache_path)"
  if [ "$force" != "--refresh" ] && is_fresh; then
    printf '%s\n' "$cache"
    return 0
  fi

  local owner projects numbers number fields items login
  owner="$(gh repo view --json owner --jq .owner.login)" || die "cannot resolve the repository owner"
  projects="$(gh project list --owner "$owner" --format json)" || die "gh project list failed (rate limit? see 'gh-board.sh rate')"
  numbers="$(resolve_numbers "$projects" "$title")"
  if [ -z "$numbers" ]; then
    projects="$(gh project list --owner @me --format json)" || die "gh project list --owner @me failed"
    numbers="$(resolve_numbers "$projects" "$title")"
  fi
  [ -n "$numbers" ] || die "no project titled '$title'"
  [ "$(wc -l <<<"$numbers" | tr -d ' ')" -eq 1 ] || die "several projects titled '$title': $(tr '\n' ' ' <<<"$numbers")"
  number="$(head -n 1 <<<"$numbers")"
  login="$(jq -r --arg title "$title" '.projects[] | select(.title == $title) | .owner.login' <<<"$projects" | head -n 1)"

  fields="$(gh project field-list "$number" --owner "$login" --format json)" || die "gh project field-list failed"
  items="$(gh project item-list "$number" --owner "$login" --limit 1000 --format json)" || die "gh project item-list failed"

  dir="$(mktemp -d)"
  trap 'rm -rf "$dir"' EXIT
  printf '%s' "$projects" >"$dir/projects.json"
  printf '%s' "$fields" >"$dir/fields.json"
  printf '%s' "$items" >"$dir/items.json"
  jq -n \
    --arg owner "$login" \
    --arg title "$title" \
    --slurpfile projects "$dir/projects.json" \
    --slurpfile fields "$dir/fields.json" \
    --slurpfile items "$dir/items.json" \
    '{
      taken_at: (now | todate),
      owner: $owner,
      project: ($projects[0].projects[] | select(.title == $title)),
      status_field: ($fields[0].fields[] | select(.name == "Status")),
      items: ($items[0].items | map({
        id,
        status,
        title,
        content: {number: .content.number, type: .content.type}
      }))
    }' >"$dir/board.json"
  cp "$dir/board.json" "$(ids_path)"
  mv "$dir/board.json" "$cache"
  rm -rf "$dir"
  trap - EXIT
  printf '%s\n' "$cache"
}

require_cache() {
  local cache
  cache="$(cache_path)"
  [ -f "$cache" ] || die "no board snapshot; run: gh-board.sh snapshot <project-title>"
  printf '%s\n' "$cache"
}

item() {
  local id="${1:-}" cache
  [ -n "$id" ] || die "usage: gh-board.sh item <story-id>"
  cache="$(require_cache)"
  jq -e --argjson id "$id" \
    '.items[] | select(.content.number == $id) | {item_id: .id, status, title}' "$cache" \
    || die "story #$id is not on the board snapshot (refresh it: gh-board.sh snapshot <project-title> --refresh)"
}

status() {
  local id="${1:-}" cache
  [ -n "$id" ] || die "usage: gh-board.sh status <story-id>"
  cache="$(require_cache)"
  jq -er --argjson id "$id" '.items[] | select(.content.number == $id) | .status' "$cache" \
    || die "story #$id is not on the board snapshot (refresh it: gh-board.sh snapshot <project-title> --refresh)"
}

rate() {
  local min="" left reset_at core line last_reset=""
  for _ in 1 2 3; do
    line="$(gh api graphql -f query='{rateLimit{remaining resetAt}}' \
      --jq '.data.rateLimit | "\(.remaining) \(.resetAt)"' 2>/dev/null)" || continue
    left="${line%% *}"
    reset_at="${line#* }"
    [ -n "$left" ] || continue
    if [ -z "$min" ] || [ "$left" -lt "$min" ]; then min="$left"; fi
    [ -n "$last_reset" ] || last_reset="$reset_at"
  done
  [ -n "$min" ] || die "cannot read the GraphQL rate limit"
  core="$(gh api rate_limit --jq '.resources.core | "\(.remaining) \(.reset)"' 2>/dev/null || true)"
  printf 'graphql: %s left (worst of 3), resets %s\n' "$min" "$last_reset"
  [ -n "$core" ] && printf 'core: %s left, resets %s (epoch)\n' "${core% *}" "${core#* }"
}

ids() {
  local cache
  cache="$(require_cache)"
  jq -c '{
    project_id: .project.id,
    project_number: .project.number,
    status_field_id: .status_field.id,
    options: (.status_field.options | map({(.name): .id}) | add)
  }' "$cache"
}

card_id() {
  jq -er --argjson id "$1" '.items[] | select(.content.number == $id) | .id' "$2" 2>/dev/null
}

set_status() {
  local id="${1:-}" name="${2:-}" cache source item option current title err
  [ -n "$id" ] && [ -n "$name" ] || die "usage: gh-board.sh set-status <story-id> <status-name>"
  cache="$(cache_path)"
  source="$cache"
  [ -f "$source" ] || source="$(ids_path)"
  [ -f "$source" ] || die "no board snapshot; run: gh-board.sh snapshot <project-title>"
  if ! item="$(card_id "$id" "$source")"; then
    title="$(jq -r .project.title "$source")"
    snapshot "$title" --refresh >/dev/null
    source="$cache"
    item="$(card_id "$id" "$source")" || {
      printf 'gh-board: story #%s is not on the board %s, even after a refresh\n' "$id" "$title" >&2
      exit 3
    }
  fi
  option="$(jq -er --arg name "$name" '.status_field.options[] | select(.name == $name) | .id' "$source")" || {
    printf "gh-board: the board has no status '%s'; it has: %s\n" "$name" \
      "$(jq -r '[.status_field.options[].name] | join(", ")' "$source")" >&2
    exit 4
  }
  current=""
  [ "$source" = "$cache" ] && current="$(jq -r --argjson id "$id" '.items[] | select(.content.number == $id) | .status' "$cache")"
  if [ "$current" = "$name" ]; then
    printf '#%s unchanged: already %s\n' "$id" "$name"
    return 0
  fi
  local edit=(project item-edit --project-id "$(jq -r .project.id "$source")" --id "$item"
    --field-id "$(jq -r .status_field.id "$source")" --single-select-option-id "$option")
  if ! err="$(gh "${edit[@]}" 2>&1 >/dev/null)"; then
    if ! grep -qi 'rate limit' <<<"$err"; then
      printf 'gh-board: the status write failed: %s\n' "$err" >&2
      exit 1
    fi
    local reset wait
    reset="$(gh api rate_limit --jq .resources.graphql.reset 2>/dev/null || echo 0)"
    wait=$((reset - $(date +%s) + 5))
    [ "$wait" -gt 0 ] && sleep "$wait"
    err="$(gh "${edit[@]}" 2>&1 >/dev/null)" || {
      printf 'gh-board: rate limited again after one wait (graphql, reset %s): %s\n' "$reset" "$err" >&2
      exit 5
    }
  fi
  rm -f "$cache"
  printf '#%s → %s\n' "$id" "$name"
}

case "${1:-}" in
snapshot)
  shift
  snapshot "$@"
  ;;
item)
  shift
  item "$@"
  ;;
status)
  shift
  status "$@"
  ;;
ids)
  ids
  ;;
set-status)
  shift
  set_status "$@"
  ;;
rate)
  rate
  ;;
clear)
  rm -f "$(cache_path)"
  ;;
*)
  die "usage: gh-board.sh snapshot|item|status|ids|set-status|rate|clear"
  ;;
esac
