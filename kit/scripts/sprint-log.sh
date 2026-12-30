#!/usr/bin/env bash
# The sprint events log: one line per event, appended to the sprint folder's events.log, read by a retro.
#
# Usage:
#   sprint-log.sh <sprint-dir> <event> <#id|-> [key=value ...]   # stamp the time, append one line
#   sprint-log.sh <sprint-dir> <event> <#id|-> [key=value ...] -- <event> ...   # several lines: all of them, or none
#   sprint-log.sh path <sprint-dir>                              # print the log's path
#
# The sprint folder is .bir/sprints/<YYYY-MM-DD-slug>/ and the log is its events.log. Each line is the UTC time, then every field as key="value":
#   2026-12-19T10:58:21Z event="phase.start" story="42" agent="reviewer" next="implement 42"
# Every value is quoted; a \ or " inside it is escaped with a backslash (\\, \"), a line break or tab as \n, \r, \t,
# so a line is always one line. A run-level event (story -) has no story key. The time comes from this script, never
# from the caller. Lines are only appended, never edited. The events are a closed set (EVENTS below), so a script can
# read the log without guessing.
set -euo pipefail
# Bash 5.2+ treats a \ in a ${var//pattern/replacement} replacement as an escape: keep the older, literal behaviour.
shopt -u patsub_replacement 2>/dev/null || true

EVENTS=" run.start run.resume run.wakeup run.stop run.end story.queued story.skipped story.wait lane.assign lane.free
phase.start phase.end gate.open gate.answer merge.staged merge.handoff story.shipped story.verified story.dropped phase.note
plan.drift llm.usage "

die() {
  printf 'sprint-log: %s\n' "$*" >&2
  exit 1
}

log_path() {
  local dir="${1%/}"
  [ -d "$dir" ] || die "no such sprint folder: $dir"
  printf '%s/events.log\n' "$dir"
}

# Quote a value: \ first, then ", then the control characters that would break the line.
format_value() {
  local value="$1" bs='\'
  value="${value//"$bs"/$bs$bs}"
  value="${value//\"/$bs\"}"
  value="${value//$'\n'/${bs}n}"
  value="${value//$'\r'/${bs}r}"
  value="${value//$'\t'/${bs}t}"
  printf '"%s"' "$value"
}

# Check one event, and add its line to OUT.
add_line() {
  [ "$#" -ge 2 ] || die "usage: sprint-log.sh <sprint-dir> <event> <#id|-> [key=value ...] [-- <event> ...]"
  local event="$1" story="$2"
  shift 2
  [[ "$EVENTS" == *[[:space:]]"$event"[[:space:]]* ]] || die "unknown event: $event"
  [[ "$story" == "-" || "$story" =~ ^#[0-9]+$ ]] || die "the story is #<id> or -: $story"

  local line pair key
  line="$(date -u +%Y-%m-%dT%H:%M:%SZ) event=$(format_value "$event")"
  [ "$story" = "-" ] || line+=" story=$(format_value "${story#\#}")"
  for pair in "$@"; do
    key="${pair%%=*}"
    [[ "$pair" == *=* && "$key" =~ ^[a-z][a-z_]*$ ]] || die "not a key=value pair: $pair"
    [[ "$key" != event && "$key" != story ]] || die "$key is set by the script: $pair"
    line+=" $key=$(format_value "${pair#*=}")"
  done
  OUT+="$line"$'\n'
}

# A pair always has a =, so a lone -- can only end an event.
append() {
  local log word
  local -a event=()
  log="$(log_path "$1")"
  shift
  OUT=""
  for word in "$@"; do
    if [ "$word" = "--" ]; then
      add_line ${event[@]+"${event[@]}"}
      event=()
    else
      event+=("$word")
    fi
  done
  add_line ${event[@]+"${event[@]}"}
  printf '%s' "$OUT" >>"$log"
}

case "${1:-}" in
  path)
    [ "$#" -eq 2 ] || die "usage: sprint-log.sh path <sprint-dir>"
    log_path "$2"
    ;;
  "" | -h | --help)
    sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'
    ;;
  *) append "$@" ;;
esac
