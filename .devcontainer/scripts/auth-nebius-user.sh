#!/usr/bin/env bash
# One-time interactive Nebius user login for local containers. Run manually.
# Creates the SAME profile name that init-runtime.sh looks for (NEBIUS_PROFILE, default "course").
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${WORKSPACE_DIR:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
LOG_TAG="auth"
# shellcheck source=lib.sh
source "${SCRIPT_DIR}/lib.sh"

require_cmd nebius python3
init_context "$REPO_DIR"
: "${NEBIUS_PROJECT_ID:?Set NEBIUS_PROJECT_ID (environment or .env)}"

if nebius_activate "$NEBIUS_PROFILE"; then
    log "Profile '${NEBIUS_PROFILE}' already exists and is now active. Checking the login."
    # A profile can exist while its login has expired. This call logs in again if needed.
    nebius iam whoami --no-browser \
        || die "The login of profile '${NEBIUS_PROFILE}' does not work. See the message above."
    log "The login works."
    exit 0
fi

log "Creating profile '${NEBIUS_PROFILE}' without a browser."
log "If the 127.0.0.1:<port> redirect cannot complete, forward that port, or use a service-account credentials file (see README)."
nebius profile create "$NEBIUS_PROFILE" \
    --endpoint api.nebius.cloud \
    --federation-endpoint auth.nebius.com \
    --parent-id "$NEBIUS_PROJECT_ID" \
    --no-browser
nebius_activate "$NEBIUS_PROFILE" || die "Profile was created but could not be activated."
log "Done. Verify with: bash .devcontainer/mediactl cloud"
