#!/usr/bin/env bash

# Exercises the tmux-backup autosave loop against a throwaway tmux server with its own socket,
# home and state directory. The tmux server and saved state of whoever runs this are never
# touched.
#
# Needs tmux, tmux-backup and script(1) on PATH.

set -u

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
autosave_script="$repo/tmux/.config/tmux/tmux-backup-autosave.sh"

sandbox="$(mktemp -d)"
mkdir -p "$sandbox/home" "$sandbox/socket"
export HOME="$sandbox/home"
export TMUX_TMPDIR="$sandbox/socket"
export XDG_STATE_HOME="$sandbox/state"
unset TMUX TMUX_PANE XDG_CONFIG_HOME
state_dir="$XDG_STATE_HOME/tmux-backup"

failures=0

cleanup() {
    tmux kill-server 2>/dev/null
    # shellcheck disable=SC2046
    kill $(jobs -p) 2>/dev/null
    rm -rf "$sandbox"
}
trap cleanup EXIT

check() {
    local description="$1"
    shift
    if "$@"; then
        echo "ok   $description"
    else
        echo "FAIL $description"
        failures=$((failures + 1))
    fi
}

wait_until() {
    local attempts=50
    until "$@"; do
        attempts=$((attempts - 1))
        [ "$attempts" -gt 0 ] || return 1
        sleep 0.2
    done
}

# tmux-backup autosaves on behalf of an attached client, so the sandbox needs one on a pty.
start_server_with_a_client() {
    tmux new-session -d -s alpha
    sleep 120 | script -qfc "tmux attach -t alpha" /dev/null >/dev/null 2>&1 &
    wait_until client_is_attached
}

client_is_attached() {
    [ -n "$(tmux list-clients 2>/dev/null)" ]
}

server_pid() {
    tmux display-message -p '#{pid}'
}

backup_count() {
    find "$state_dir" -name 'backup-*.tar.zst' 2>/dev/null | wc -l
}

autosave_exists() {
    [ -f "$state_dir/autosave.tar.zst" ]
}

start_server_with_a_client
"$autosave_script" "$(server_pid)" 1 &
loop_pid=$!

check "the loop writes an autosave while a client is attached" wait_until autosave_exists
check "a loop with no earlier autosave adds no backup" [ "$(backup_count)" -eq 0 ]

tmux kill-server
loop_has_exited() { ! kill -0 "$loop_pid" 2>/dev/null; }
check "the loop exits once its server is gone" wait_until loop_has_exited

# A server started after a crash must not cost the autosave the crash left behind.
tmux new-session -d -s beta
"$autosave_script" "$(server_pid)" 600 &
autosave_was_kept() { [ "$(backup_count)" -eq 1 ]; }
check "the next server keeps the previous autosave as a backup" wait_until autosave_was_kept

kept_backup="$(find "$state_dir" -name 'backup-*.tar.zst')"
check "the kept backup is a copy of that autosave" \
    cmp -s "$kept_backup" "$state_dir/autosave.tar.zst"

echo
if [ "$failures" -eq 0 ]; then
    echo "all checks passed"
else
    echo "$failures check(s) failed"
fi
exit "$failures"
