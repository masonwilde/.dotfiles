#!/usr/bin/env bash

# what directories should be installable by all users including the root user
base=(
    bash
    vim
    nvim
    tmux
    zsh
    p10k
    git
    claude
    ccstatusline
    opencode
    helix
    alacritty
)

# folders that should, or only need to be installed for a local user
useronly=(
)

uname_var="$(uname -s)"

install_jq() {
    echo "Installing jq"
    if [ "${uname_var}" = "Darwin" ] && command -v brew >/dev/null; then
        brew install jq
    elif command -v apt-get >/dev/null; then
        if [ "$(id -u)" -eq 0 ]; then
            apt-get install -y jq
        else
            sudo apt-get install -y jq
        fi
    else
        echo "No supported package manager found (brew or apt-get)." >&2
        return 1
    fi
}

# The filter below is required and runs jq, so without jq git cannot stage or
# check out claude/.claude/settings.json.
if ! command -v jq >/dev/null && ! install_jq; then
    echo "jq is missing and could not be installed. Install it and rerun $0." >&2
    exit 1
fi

# Keep Claude Code's model choice out of the repo. See .gitfilters/claude-settings-model.
# Each side passes the file through untouched when the script is not in the
# tree, as while a rebase replays commits from before it existed.
repo="$(dirname "$0")"
claude_filter() {
    echo "sh -c 'if [ -f .gitfilters/claude-settings-model ]; then exec bash .gitfilters/claude-settings-model $1; else exec cat; fi'"
}
git -C "${repo}" config filter.claude-settings-model.clean "$(claude_filter clean)"
git -C "${repo}" config filter.claude-settings-model.smudge "$(claude_filter smudge)"
git -C "${repo}" config filter.claude-settings-model.required true

# run the stow command for the passed in directory ($2) in location $1
stowit() {
    usr=$1
    app=$2

    # Dry run to find conflicts, back them up
    conflicts=$(stow -n -v -R -t "${usr}" "${app}" 2>&1 | grep "existing target" | sed 's/.*existing target //' | sed 's/ since.*//')
    for file in $conflicts; do
        target="${usr}/${file}"
        if [ -e "$target" ] && [ ! -L "$target" ]; then
            echo "Backing up $target -> ${target}.bak"
            mv "$target" "${target}.bak"
        fi
    done

    stow -v -R -t "${usr}" "${app}"
}

echo ""
echo "Stowing apps for user: ${whoami}"

# install apps available to local users and root
for app in ${base[@]}; do
    echo "$app"
    stowit "${HOME}" $app
done

# install only user space folders
for app in ${useronly[@]}; do
    if [[ ! "$(whoami)" = *"root"* ]]; then
        stowit "${HOME}" $app
    fi
done

echo ""
echo "##### ALL DONE"
