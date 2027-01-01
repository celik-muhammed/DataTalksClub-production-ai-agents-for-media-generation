#!/usr/bin/env bash
# Add the Nebius CLI, AWS CLI v2 and uv to a plain `docker run` container (e.g. pytorch/pytorch, root user).
# Idempotent: safe to re-run on every new container. Skips anything already installed.
#
# Usage (inside the container, from the repo root):
#   bash .devcontainer/scripts/bootstrap-plain-docker.sh
#
# All three go to /usr/local/bin, so every shell AND every Jupyter kernel finds them
# (fixes FileNotFoundError 'nebius' / 'aws'). Config lives in ~/.nebius and ~/.aws:
# mount those as named volumes to keep your login across containers (see README).
set -Eeuo pipefail

log() { printf '[bootstrap] %s\n' "$*"; }
die() { printf '[bootstrap] ERROR: %s\n' "$*" >&2; exit 1; }

[[ "$(id -u)" == "0" ]] || die "Run as root (the pytorch image default). For a non-root image use the dev container instead."
command -v apt-get >/dev/null 2>&1 || die "apt-get not found: this script supports Debian/Ubuntu images only."

need=()
for pkg in ca-certificates curl unzip gnupg git util-linux; do
    dpkg -s "$pkg" >/dev/null 2>&1 || need+=("$pkg")
done
if ((${#need[@]})); then
    log "Installing: ${need[*]}"
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "${need[@]}"
    rm -rf /var/lib/apt/lists/*
fi

# AWS CLI v2, system-wide (--system => /usr/local/bin). Downloads into a temp dir, never into /work.
if ! command -v aws >/dev/null 2>&1; then
    log "Installing AWS CLI v2"
    tmp="$(mktemp -d)"
    (cd "$tmp" && curl -fsSL https://awscli.amazonaws.com/v2/install.sh | bash -s -- --system)
    rm -rf "$tmp"
fi

# Nebius CLI under /opt, NOT ~/.nebius: ~/.nebius is the (mounted) config volume and would hide it.
if ! command -v nebius >/dev/null 2>&1; then
    log "Installing Nebius CLI"
    mkdir -p /opt/nebius-cli
    HOME=/opt/nebius-cli bash -c 'curl -sSL https://artifacts.nebius.cloud/cli/install.sh | bash' >/dev/null
    ln -sf /opt/nebius-cli/.nebius/bin/nebius /usr/local/bin/nebius
fi

# uv, system-wide too, so no shell has to change its PATH.
if ! command -v uv >/dev/null 2>&1; then
    log "Installing uv"
    curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
fi

mkdir -p "${HOME}/.nebius" "${HOME}/.aws"
chmod 700 "${HOME}/.nebius" "${HOME}/.aws"

log "aws:    $(aws --version 2>&1)"
log "nebius: $(nebius version 2>&1 | head -n 1)"
log "uv:     $(uv --version 2>&1)"
log "Done. Everything else in one go:     bash .devcontainer/mediactl setup"
log "Or by hand. Next (once per config volume): bash .devcontainer/mediactl auth && aws configure --profile nebius"
log "Then on every start:                 bash .devcontainer/mediactl init && bash .devcontainer/mediactl doctor"
