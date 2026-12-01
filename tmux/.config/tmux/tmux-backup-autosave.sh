#!/bin/sh

# Keeps a rolling tmux-backup autosave for `tmux-backup restore` while the tmux server that
# started this is alive. tmux.conf runs it once per server.
#
# The autosave left by the previous server is first kept as an ordinary backup. A server started
# after a crash would otherwise overwrite the state worth restoring with its own empty one.
#
# Usage: tmux-backup-autosave.sh <tmux server pid> [seconds between autosaves]

server_pid="$1"
interval_seconds="${2:-300}"
state_dir="${XDG_STATE_HOME:-$HOME/.local/state}/tmux-backup"

command -v tmux-backup >/dev/null 2>&1 || exit 0

# tmux-backup run with TMUX set asks tmux for "the current client", which a job has none of.
# Without it, tmux-backup picks the most recently active attached client.
unset TMUX

if [ -f "$state_dir/autosave.tar.zst" ]; then
    cp "$state_dir/autosave.tar.zst" "$state_dir/backup-$(date +%Y%m%dT%H%M%S).000000.tar.zst"
    tmux-backup catalog compact >/dev/null 2>&1
fi

while sleep "$interval_seconds" && kill -0 "$server_pid" 2>/dev/null; do
    tmux-backup autosave --to-tmux errors >/dev/null 2>&1
done
