#!/bin/bash

set -e

install_if_missing() {
	local name="$1"
	local cmd="$2"
	shift 2
	if command -v "$cmd" >/dev/null 2>&1; then
		echo "==> $name already installed, skipping."
	else
		echo "==> Installing $name..."
		"$@"
	fi
}

# tmux-backup is in no package manager on Linux, so the release binary is pinned to a version
# and checked against the hash of the build that was audited.
install_tmux_backup() {
	local version="v0.8.0" target sha256
	case "$(uname -s)-$(uname -m)" in
		Linux-x86_64)
			target="x86_64-unknown-linux-musl"
			sha256="a699202f493613d5ad0d3f3d15d875c55673157bbe6bc1bd3d49c8b7341c609a"
			;;
		*)
			echo "==> No pinned tmux-backup build for $(uname -s)-$(uname -m), skipping."
			return 0
			;;
	esac

	local download
	download="$(mktemp)"
	curl -fsSL -o "$download" \
		"https://github.com/graelo/tmux-backup/releases/download/$version/tmux-backup-$target"
	echo "$sha256  $download" | sha256sum -c - >/dev/null
	mkdir -p "$HOME/.local/bin"
	install -m 755 "$download" "$HOME/.local/bin/tmux-backup"
	rm -f "$download"
}

# zsh/.zshrc loads worktrunk's shell hook and completes `wt switch`, so `wt` belongs on every machine.
install_worktrunk() {
	if ! command -v cargo >/dev/null 2>&1; then
		echo "==> cargo not found, skipping Worktrunk. Install Rust with rustup and rerun."
		return 0
	fi
	cargo install worktrunk --locked
}

install_if_missing "tmux-backup" tmux-backup install_tmux_backup
install_if_missing "Worktrunk" wt install_worktrunk
install_if_missing "Bun" bun bash -c "curl -fsSL https://bun.com/install | bash"
install_if_missing "Claude Code" claude bash -c "curl -fsSL https://claude.ai/install.sh | bash"
install_if_missing "Codex" codex sh -c "curl -fsSL https://chatgpt.com/codex/install.sh | sh"
install_if_missing "OpenCode" opencode bash -c "curl -fsSL https://opencode.ai/install | bash"

echo "==> All external tools installed."
