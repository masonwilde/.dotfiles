#!/usr/bin/env bash

# Exercises tmux-state and the autosave loop against a throwaway tmux server with its own
# socket, home and state directory. The tmux server and saved state of whoever runs this are
# never touched.
#
# Needs tmux, tmux-backup and script(1) on PATH.

set -u

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
autosave_script="$repo/tmux/.config/tmux/tmux-state-autosave.sh"

sandbox="$(mktemp -d)"
mkdir -p "$sandbox/home" "$sandbox/socket" "$sandbox/dirs/a" "$sandbox/dirs/b" "$sandbox/dirs/c"
export HOME="$sandbox/home"
export TMUX_TMPDIR="$sandbox/socket"
export XDG_STATE_HOME="$sandbox/state"
unset TMUX TMUX_PANE XDG_CONFIG_HOME
state_dir="$XDG_STATE_HOME/tmux-backup"

# shellcheck source=/dev/null
. "$repo/bash/.functions"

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

build_sessions() {
    tmux new-session -d -s alpha -n editor -c "$sandbox/dirs/a"
    tmux split-window -h -t alpha:editor -c "$sandbox/dirs/b"
    tmux new-window -t alpha -n logs -c "$sandbox/dirs/c"
    tmux new-session -d -s beta -n notes -c "$sandbox/dirs/b"
}

# Everything a restore must bring back: names, directories and where each pane sits.
layout_snapshot() {
    tmux list-panes -a -F \
        '#{session_name} #{window_index} #{window_name} #{pane_index} #{pane_current_path} #{pane_width}x#{pane_height}+#{pane_left}+#{pane_top}'
}

attach_a_client() {
    sleep 120 | script -qfc "tmux attach -t alpha" /dev/null >/dev/null 2>&1 &
    wait_until client_is_attached
}

client_is_attached() {
    [ -n "$(tmux list-clients 2>/dev/null)" ]
}

backup_count() {
    find "$state_dir" -name 'backup-*.tar.zst' 2>/dev/null | wc -l
}

server_is_gone() {
    ! tmux has-session 2>/dev/null
}

# --- save, then restore onto a fresh server -------------------------------------------------

tmux-state restore >/dev/null 2>&1
check "restore fails when nothing was ever saved" [ $? -ne 0 ]
check "a failed restore leaves no server running" server_is_gone

build_sessions
attach_a_client
before="$(layout_snapshot)"

check "the sandbox holds two sessions, three windows and four panes" \
    [ "$(echo "$before" | wc -l)" -eq 4 ]

tmux-state save >/dev/null
check "save writes one archive" [ "$(backup_count)" -eq 1 ]

restore_refusal="$(tmux-state restore 2>&1)"
check "restore refuses while a server is running" [ $? -ne 0 ]
check "the refusal says why" grep -q "already running" <<<"$restore_refusal"
check "a refused restore leaves the sessions alone" [ "$(layout_snapshot)" = "$before" ]

tmux kill-server
wait_until server_is_gone

tmux-state restore >/dev/null
check "restore succeeds with no server running" [ $? -eq 0 ]
check "restore brings back every session, window, pane, directory and layout" \
    [ "$(layout_snapshot)" = "$before" ]
check "restore leaves no placeholder session behind" \
    [ "$(tmux list-sessions -F '#{session_name}' | sort | tr '\n' ' ')" = "alpha beta " ]

# --- autosave loop --------------------------------------------------------------------------

attach_a_client
backups_before_loop="$(backup_count)"
"$autosave_script" "$(tmux display-message -p '#{pid}')" 1 &
loop_pid=$!

autosave_exists() { [ -f "$state_dir/autosave.tar.zst" ]; }
check "the loop writes an autosave while a client is attached" wait_until autosave_exists
check "a loop with no earlier autosave adds no backup" \
    [ "$(backup_count)" -eq "$backups_before_loop" ]

tmux kill-server
loop_has_exited() { ! kill -0 "$loop_pid" 2>/dev/null; }
check "the loop exits once its server is gone" wait_until loop_has_exited

# A server started after a crash must not cost the autosave the crash left behind.
build_sessions
"$autosave_script" "$(tmux display-message -p '#{pid}')" 600 &
autosave_was_kept() { [ "$(backup_count)" -eq $((backups_before_loop + 1)) ]; }
check "the next server keeps the previous autosave as a backup" wait_until autosave_was_kept

newest_backup="$(find "$state_dir" -name 'backup-*.tar.zst' | sort | tail -n 1)"
check "the kept backup is a copy of that autosave" \
    cmp -s "$newest_backup" "$state_dir/autosave.tar.zst"

echo
if [ "$failures" -eq 0 ]; then
    echo "all checks passed"
else
    echo "$failures check(s) failed"
fi
exit "$failures"
