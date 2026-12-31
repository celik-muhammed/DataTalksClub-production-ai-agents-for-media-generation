#!/usr/bin/env bash
# Idempotent runtime initialisation; runs on EVERY container start (postStartCommand).
# Never creates service accounts or access keys, never opens a browser, never needs the network.
# Usage: init-runtime.sh [--force]    (--force re-applies the AWS non-secret settings)
set -Eeuo pipefail
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${WORKSPACE_DIR:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
LOG_TAG="runtime"
# shellcheck source=lib.sh
source "${SCRIPT_DIR}/lib.sh"

FORCE="${RUNTIME_FORCE:-false}"
for arg in "$@"; do
    case "$arg" in
        --force) FORCE=true ;;
        *) die "Unknown argument: ${arg}" ;;
    esac
done

: "${HOME:?HOME must be set}"
require_cmd aws nebius python3
init_context "$REPO_DIR"

TMP_FILE=""
trap 'rm -f "${TMP_FILE:-}"' EXIT

for d in "${HOME}/.aws" "${HOME}/.nebius"; do
    mkdir -p "$d"
    [[ -w "$d" ]] || die "${d} is not writable (a root-owned volume from an older build?). Remove that named volume and rebuild."
    chmod 700 "$d"
done

# Serialise concurrent starters (two windows, a tool and a terminal, ...).
if command -v flock >/dev/null 2>&1; then
    exec 9> "${HOME}/.nebius/.init.lock"
    flock -w 60 9 || die "Could not acquire the init lock within 60 s."
fi

# ------------------------------------------------------------------ AWS CLI
apply_aws_config() {
    local -a pairs=(
        "region=${AWS_DEFAULT_REGION}"
        "endpoint_url=${S3_ENDPOINT}"
        "retry_mode=${AWS_RETRY_MODE}"
        "max_attempts=${AWS_MAX_ATTEMPTS}"
        "cli_connect_timeout=${AWS_CLI_CONNECT_TIMEOUT}"
        "cli_read_timeout=${AWS_CLI_READ_TIMEOUT}"
        "s3.max_concurrent_requests=${AWS_MAX_CONCURRENT_REQUESTS}"
    )
    if [[ "$AWS_ADDRESSING_STYLE" != "auto" ]]; then
        pairs+=("s3.addressing_style=${AWS_ADDRESSING_STYLE}")
    fi

    local fingerprint marker pair
    fingerprint="$(printf '%s\n' "${pairs[@]}" | sha256sum | cut -d' ' -f1)"
    marker="${HOME}/.aws/.runtime-${AWS_PROFILE}.sha256"

    if ! truthy "$FORCE" && [[ -f "$marker" && "$(<"$marker")" == "$fingerprint" ]]; then
        log "AWS settings for '${AWS_PROFILE}' already applied."
        return 0
    fi
    # Only non-secret settings are written; env credentials are never copied to disk.
    for pair in "${pairs[@]}"; do
        aws configure set "${pair%%=*}" "${pair#*=}" --profile "$AWS_PROFILE"
    done
    printf '%s' "$fingerprint" > "$marker"
    log "AWS settings applied to profile '${AWS_PROFILE}'."
}

aws_credential_source() {
    if [[ -n "${AWS_ACCESS_KEY_ID:-}" || -n "${AWS_SECRET_ACCESS_KEY:-}" ]]; then
        [[ -n "${AWS_ACCESS_KEY_ID:-}" ]] || die "AWS_SECRET_ACCESS_KEY is set but AWS_ACCESS_KEY_ID is missing."
        [[ -n "${AWS_SECRET_ACCESS_KEY:-}" ]] || die "AWS_ACCESS_KEY_ID is set but AWS_SECRET_ACCESS_KEY is missing."
        AWS_SOURCE="environment"
    elif aws configure get aws_access_key_id --profile "$AWS_PROFILE" >/dev/null 2>&1 \
        && aws configure get aws_secret_access_key --profile "$AWS_PROFILE" >/dev/null 2>&1; then
        AWS_SOURCE="profile"
    else
        AWS_SOURCE="missing"
        problem "No S3 credentials. Local: aws configure --profile ${AWS_PROFILE}. Codespaces: set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY secrets."
    fi
}

# ------------------------------------------------------------------ Nebius CLI
nebius_service_account() {
    [[ -n "${NEBIUS_PROJECT_ID:-}" ]] || die "NEBIUS_PROJECT_ID is required for service-account auth."
    local credential_file="${HOME}/.nebius/${NEBIUS_PROFILE}-credentials.json"
    local marker="${HOME}/.nebius/.${NEBIUS_PROFILE}.project"

    TMP_FILE="$(mktemp "${HOME}/.nebius/.credentials.XXXXXX")"
    printf '%s' "$NEBIUS_SERVICE_ACCOUNT_CREDENTIALS" > "$TMP_FILE"
    python3 -c 'import json,sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$TMP_FILE" \
        || die "NEBIUS_SERVICE_ACCOUNT_CREDENTIALS is not valid JSON."
    chmod 600 "$TMP_FILE"
    if cmp -s "$TMP_FILE" "$credential_file" 2>/dev/null; then
        rm -f "$TMP_FILE"
    else
        mv -f "$TMP_FILE" "$credential_file"
    fi
    TMP_FILE=""

    if nebius_activate "$NEBIUS_PROFILE"; then
        if [[ -f "$marker" && "$(<"$marker")" != "$NEBIUS_PROJECT_ID" ]]; then
            problem "Profile '${NEBIUS_PROFILE}' was created for a different project than NEBIUS_PROJECT_ID. Use another NEBIUS_PROFILE name, or delete that profile and restart."
        fi
    else
        log "Creating Nebius service-account profile '${NEBIUS_PROFILE}'."
        tmo nebius profile create "$NEBIUS_PROFILE" \
            --endpoint api.nebius.cloud \
            --service-account-file "$credential_file" \
            --parent-id "$NEBIUS_PROJECT_ID" >/dev/null
        printf '%s' "$NEBIUS_PROJECT_ID" > "$marker"
        nebius_activate "$NEBIUS_PROFILE" || die "Profile '${NEBIUS_PROFILE}' was created but could not be activated."
    fi
    NEBIUS_SOURCE="service-account"
}

nebius_existing() {
    if nebius_activate "$NEBIUS_PROFILE"; then
        NEBIUS_SOURCE="profile"
    else
        NEBIUS_SOURCE="missing"
        problem "No Nebius profile '${NEBIUS_PROFILE}'. Run: bash .devcontainer/mediactl auth   (or provide NEBIUS_SERVICE_ACCOUNT_CREDENTIALS)."
    fi
}

setup_nebius() {
    case "$NEBIUS_AUTH_MODE" in
        none) NEBIUS_SOURCE="skipped" ;;
        service-account)
            [[ -n "${NEBIUS_SERVICE_ACCOUNT_CREDENTIALS:-}" ]] || die "NEBIUS_AUTH_MODE=service-account but NEBIUS_SERVICE_ACCOUNT_CREDENTIALS is empty."
            nebius_service_account ;;
        user) nebius_existing ;;
        auto)
            if [[ -n "${NEBIUS_SERVICE_ACCOUNT_CREDENTIALS:-}" ]]; then nebius_service_account; else nebius_existing; fi ;;
    esac
}

# Docker-style *_FILE convention: read the credentials JSON from a mounted file instead of an env var.
if [[ -z "${NEBIUS_SERVICE_ACCOUNT_CREDENTIALS:-}" && -n "${NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE:-}" ]]; then
    [[ -r "$NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE" ]] || die "NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE is not readable: ${NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE}"
    NEBIUS_SERVICE_ACCOUNT_CREDENTIALS="$(<"$NEBIUS_SERVICE_ACCOUNT_CREDENTIALS_FILE")"
    export NEBIUS_SERVICE_ACCOUNT_CREDENTIALS
fi

AWS_SOURCE=""; NEBIUS_SOURCE=""
apply_aws_config
aws_credential_source
setup_nebius
log "Ready: aws=${AWS_SOURCE} (profile ${AWS_PROFILE}, ${AWS_DEFAULT_REGION}); nebius=${NEBIUS_SOURCE} (profile ${NEBIUS_PROFILE})."
if [[ "$AWS_SOURCE" == "profile" ]]; then
    log "For 'aws' in your own shell, run: export AWS_PROFILE=${AWS_PROFILE}"
fi
finish
