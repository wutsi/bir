#!/usr/bin/env bash
# The sprint events log: one line per event, appended next to the ship-sprint run file, read by a retro.
#
# Usage:
#   sprint-log.sh <run-file> <event> <#id|-> [key=value ...]   # stamp the time, append one line
#   sprint-log.sh path <run-file>                              # print the log's path
#
# The log is <run-file without .md>.events.log. Each line is the UTC time, then every field as key="value":
#   2026-12-19T10:58:21Z event="phase.start" story="42" agent="reviewer" next="implement 42"
# Every value is quoted; a \ or " inside it is escaped with a backslash (\\, \"), a line break or tab as \n, \r, \t,
# so a line is always one line. A run-level event (story -) has no story key. The time comes from this script, never
# from the caller. Lines are only appended, never edited. The events are a closed set (EVENTS below), so a script can
# read the log without guessing.
set -euo pipefail
# Bash 5.2+ treats a \ in a ${var//pattern/replacement} replacement as an escape: keep the older, literal behaviour.
shopt -u patsub_replacement 2>/dev/null || true

EVENTS=" run.start run.resume run.wakeup run.stop run.end story.queued story.skipped story.wait lane.assign lane.free
phase.start phase.end gate.open gate.answer merge.staged merge.conflict story.shipped story.dropped "

die() {
  printf 'sprint-log: %s\n' "$*" >&2
  exit 1
}

log_path() {
  local run="$1"
  case "$run" in
    *.md) printf '%s.events.log\n' "${run%.md}" ;;
    *) die "the run file must end in .md: $run" ;;
  esac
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

append() {
  [ "$#" -ge 3 ] || die "usage: sprint-log.sh <run-file> <event> <#id|-> [key=value ...]"
  local run="$1" event="$2" story="$3"
  shift 3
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

  local log
  log="$(log_path "$run")"
  [ -d "$(dirname "$log")" ] || die "no such directory: $(dirname "$log")"
  printf '%s\n' "$line" >>"$log"
}

case "${1:-}" in
  path)
    [ "$#" -eq 2 ] || die "usage: sprint-log.sh path <run-file>"
    log_path "$2"
    ;;
  "" | -h | --help)
    sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'
    ;;
  *) append "$@" ;;
esac
