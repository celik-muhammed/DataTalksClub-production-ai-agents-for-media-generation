#!/usr/bin/env bash
# One command for a plain container: programs, Python packages, login, settings, check.
# Safe to run again at any time: it installs only what is missing and removes nothing.
#
# Usage: bash .devcontainer/mediactl setup [extra ...]
#   extra   an optional group of pyproject.toml. Without a word it is `notebooks`, all that the homeworks need.
#           `setup notebooks gpu` also loads torch and diffusers, for models on your own GPU (several GB).
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${WORKSPACE_DIR:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
LOG_TAG="setup"
# shellcheck source=lib.sh
source "${SCRIPT_DIR}/lib.sh"

(($#)) || set -- notebooks
extras=()
for name in "$@"; do
    [[ "$name" =~ ^[a-z][a-z0-9-]*$ ]] || die "Not the name of an extra: '${name}'"
    extras+=(--extra "$name")
done

init_context "$REPO_DIR"
# Ask for it now and not after a long download.
[[ -n "${NEBIUS_PROJECT_ID:-}" ]] \
    || die "NEBIUS_PROJECT_ID is missing. First: cp .devcontainer/env.example .env, then write your project ID into it."

log "1/5 programs"
for name in aws nebius uv; do
    if ! command -v "$name" >/dev/null 2>&1; then
        bash "${SCRIPT_DIR}/bootstrap-plain-docker.sh"
        hash -r
        break
    fi
done

log "2/5 Python packages (${*})"
unset VIRTUAL_ENV # an old path here only gives a warning
(cd "$REPO_DIR" && uv sync --inexact "${extras[@]}")

log "3/5 login"
bash "${SCRIPT_DIR}/auth-nebius-user.sh"

log "4/5 settings"
bash "${SCRIPT_DIR}/init-runtime.sh"

log "5/5 check"
bash "${SCRIPT_DIR}/check-cloud.sh" || die "Repair the lines with FAIL, then run this command again."
log "Ready. Once in this terminal: export AWS_PROFILE=${AWS_PROFILE}"
