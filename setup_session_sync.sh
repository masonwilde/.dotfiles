#!/usr/bin/env bash
# Joins this machine's ~/.claude/projects to the Syncthing hub on the
# framework, set up by wildelab-ansible's session_sync role. Safe to rerun.
#
# It only adds to Syncthing's config. Other folders and devices, and the
# discovery and relay settings they may rely on, are left alone, with two
# exceptions it retires (see below). Removing a folder or device from
# Syncthing's config never touches the files on disk.
#
# Afterwards, add the device ID it prints to session_sync_peers in
# wildelab-ansible's inventory/host_vars/framework.yml and run
# playbooks/setup/session_sync.yml. Until then the hub refuses this machine.
#
# One session on one machine at a time. Resuming a session elsewhere works
# once its log has synced, but the same session open on two machines at once
# leaves .sync-conflict copies.
set -euo pipefail

readonly HUB_NAME=framework
readonly HUB_ID=C43M4ZP-ABJMOEV-PUDHA3Z-ZFETKHZ-ME2OX2L-NEBXNP7-JJ7RDCG-ZZ5SLQX
readonly HUB_ADDRESS=tcp://framework.wildelab.com:22000

readonly FOLDER_ID=claude-projects
readonly FOLDER_LABEL="Claude projects"
readonly FOLDER_PATH="$HOME/.claude/projects"

# The folder this replaces: all of ~/.claude, which carried .credentials.json
# and per-machine state along with the sessions, and contains the new folder.
readonly RETIRED_FOLDER_PATHS=("~/.claude" "$HOME/.claude")
# The framework's identity before it was reinstalled. Nothing answers to it.
readonly RETIRED_DEVICE_ID=SXAFV4A-N63C4B4-MZKCOLU-TN7MAA4-LTTYJY7-KEAFY5G-RI4MQJW-X5OZUQZ

st() { syncthing cli "$@"; }

install_syncthing() {
    command -v syncthing &>/dev/null && return
    echo "==> Installing Syncthing"
    if command -v pacman &>/dev/null; then
        sudo pacman -S --needed syncthing
    elif command -v apt &>/dev/null; then
        sudo apt install -y syncthing
    elif command -v brew &>/dev/null; then
        brew install syncthing
    else
        echo "No supported package manager found" >&2
        exit 1
    fi
}

start_syncthing() {
    if [[ "$(uname -s)" == "Darwin" ]]; then
        brew services start syncthing
    else
        systemctl --user enable --now syncthing.service
    fi
}

wait_for_syncthing() {
    for _ in $(seq 30); do
        st show system &>/dev/null && return
        sleep 1
    done
    echo "Syncthing's API did not come up within 30 seconds" >&2
    exit 1
}

retire_whole_claude_folder() {
    local id path
    for id in $(st config folders list); do
        path="$(st config folders "$id" path get)"
        for retired in "${RETIRED_FOLDER_PATHS[@]}"; do
            if [[ "$path" == "$retired" ]]; then
                echo "==> Removing folder $id ($path) from Syncthing. Its files stay on disk."
                st config folders "$id" delete
            fi
        done
    done
}

retire_old_hub() {
    if st config devices list | grep -qx "$RETIRED_DEVICE_ID"; then
        echo "==> Removing the framework's old identity $RETIRED_DEVICE_ID"
        st config devices "$RETIRED_DEVICE_ID" delete
    fi
}

add_hub() {
    if st config devices list | grep -qx "$HUB_ID"; then
        return
    fi
    echo "==> Adding the hub ($HUB_NAME at $HUB_ADDRESS)"
    st config devices add --device-id "$HUB_ID" --name "$HUB_NAME" --addresses "$HUB_ADDRESS"
}

add_folder() {
    mkdir -p "$FOLDER_PATH"
    if ! st config folders list | grep -qx "$FOLDER_ID"; then
        echo "==> Adding folder $FOLDER_ID at $FOLDER_PATH"
        st config folders add --id "$FOLDER_ID" --label "$FOLDER_LABEL" \
            --path "$FOLDER_PATH" --type sendreceive
    fi
    if ! st config folders "$FOLDER_ID" devices list | grep -qx "$HUB_ID"; then
        st config folders "$FOLDER_ID" devices add --device-id "$HUB_ID"
    fi
}

my_device_id() {
    st show system | grep -o '"myID": *"[^"]*"' | grep -o '[A-Z0-9-]\{63\}'
}

install_syncthing
start_syncthing
wait_for_syncthing
retire_whole_claude_folder
retire_old_hub
add_hub
add_folder

echo
echo "This machine's device ID:"
echo "  $(my_device_id)"
echo
echo "If it is not yet in session_sync_peers in wildelab-ansible's"
echo "inventory/host_vars/framework.yml, add"
echo "  - { name: $(hostname -s), id: $(my_device_id) }"
echo "and run playbooks/setup/session_sync.yml."
