#!/usr/bin/env bash
# Install or update the bir agent kit for this user, in one line:
#
#   curl -fsSL https://raw.githubusercontent.com/wutsi/bir/main/install.sh | bash
#
# First run: clones bir into ~/.bir at the newest release and installs it (tools/bir.py install). Later runs: update
# ~/.bir to the newest release and reinstall (tools/bir.py update). Either way it then writes a `bir` command into
# ~/.local/bin and runs `bir doctor`. Arguments go to install / update: `| bash -s -- --harness claude --force`;
# `--with-skills` then also runs `bir skills`, which installs the missing third-party skills, asking before each
# command (on your terminal, even through the pipe) — add `--yes` to run them without asking.
#
# Environment:
#   BIR_VERSION   a release tag (v0.2.0) instead of the newest
#   BIR_REPO      the repository to clone (default https://github.com/wutsi/bir.git)
#   BIR_BIN_DIR   where the `bir` command goes (default ~/.local/bin)
#
# It writes only under your home directory, never as root, and never touches a ~/.bir with local changes.
# Everything is inside main(), run on the last line, so a download cut short runs nothing.

set -euo pipefail

main() {
    local home="$HOME/.bir"
    local repo="${BIR_REPO:-https://github.com/wutsi/bir.git}"
    local bin_dir="${BIR_BIN_DIR:-$HOME/.local/bin}"
    local marker="# bir command, written by install.sh"
    local with_skills="" yes="" args=() arg
    for arg in "$@"; do
        case "$arg" in
            --with-skills) with_skills=1 ;;
            --yes) yes=1 ;;
            *) args+=("$arg") ;;
        esac
    done
    set -- ${args[@]+"${args[@]}"}

    fail() { echo "bir: $*" >&2; exit 1; }

    [ "$(id -u)" != 0 ] || fail "run as your own user, not root: the kit is per user"
    command -v git >/dev/null || fail "git is required"
    command -v python3 >/dev/null || fail "python3 (3.10+) is required"
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || fail "python3 3.10+ is required ($(python3 -V))"

    if [ -L "$home" ]; then
        fail "$home is a link to $(readlink "$home"); remove the link to let bir own a clone there"
    elif [ -e "$home" ]; then
        [ -d "$home/.git" ] || fail "$home exists and is not a bir clone; move it aside"
        python3 "$home/tools/bir.py" update ${BIR_VERSION:+--version "$BIR_VERSION"} "$@"
    else
        git clone --quiet "$repo" "$home"
        local tag="${BIR_VERSION:-$(git -C "$home" tag --list 'v*' --sort=-v:refname | head -n 1)}"
        [ -n "$tag" ] || fail "no release tag in $repo"
        git -C "$home" checkout --quiet "$tag" || fail "no release $tag in $repo"
        python3 "$home/tools/bir.py" install "$@"
    fi

    local shim="$bin_dir/bir"
    if [ -e "$shim" ] && ! grep -qF "$marker" "$shim"; then
        echo "bir: $shim exists and is not bir's; left it alone (use python3 $home/tools/bir.py)" >&2
    else
        mkdir -p "$bin_dir"
        printf '#!/bin/sh\n%s\nexec python3 "$HOME/.bir/tools/bir.py" "$@"\n' "$marker" > "$shim"
        chmod +x "$shim"
        case ":$PATH:" in
            *":$bin_dir:"*) ;;
            *) echo "bir: add $bin_dir to your PATH to run \`bir\`" >&2 ;;
        esac
    fi

    if [ -n "$with_skills" ]; then
        # Piped from curl, stdin is the script: confirm on the terminal when there is one.
        if [ -n "$yes" ]; then
            python3 "$home/tools/bir.py" skills --yes || true
        elif { exec 3</dev/tty; } 2>/dev/null; then
            python3 "$home/tools/bir.py" skills <&3 || true
            exec 3<&-
        else
            python3 "$home/tools/bir.py" skills || true
        fi
    fi
    python3 "$home/tools/bir.py" doctor || true
}

main "$@"
