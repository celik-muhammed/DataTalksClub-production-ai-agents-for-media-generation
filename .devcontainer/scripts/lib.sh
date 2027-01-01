#!/usr/bin/env bash
# shellcheck shell=bash
# Shared helpers. Source this file; do not execute it.

log()  { printf '[%s] %s\n' "${LOG_TAG:-runtime}" "$*"; }
warn() { printf '[%s] WARN: %s\n' "${LOG_TAG:-runtime}" "$*" >&2; }
die()  { printf '[%s] ERROR: %s\n' "${LOG_TAG:-runtime}" "$*" >&2; exit 1; }

PROBLEMS=()
# Record a recoverable problem. It only becomes fatal in strict mode (see finish).
problem() { warn "$*"; PROBLEMS+=("$*"); }
finish() {
    if ((${#PROBLEMS[@]} > 0)) && truthy "${RUNTIME_STRICT:-false}"; then
        die "strict mode: ${#PROBLEMS[@]} problem(s) found."
    fi
    return 0
}

truthy() { case "${1,,}" in 1 | true | yes | on) return 0 ;; *) return 1 ;; esac; }

require_cmd() {
    local name
    for name in "$@"; do
        command -v "$name" >/dev/null 2>&1 || die "Required command not found: ${name}"
    done
}

# Run a command with a timeout when `timeout` exists, so offline/hung CLIs never block startup.
tmo() {
    if command -v timeout >/dev/null 2>&1; then timeout "${CMD_TIMEOUT:-30}" "$@"; else "$@"; fi
}

# Load KEY=VALUE lines from a .env file WITHOUT executing it.
# Handles: comments, `export `, CRLF, quoted values, inline " # comment" on unquoted values.
# Existing environment variables always win (Codespaces secrets, shell exports).
# An empty value or a placeholder of the course's .env.example files counts as not set, so it never hides the value of a later file.
load_dotenv() {
    local file="$1" line key value
    [[ -f "$file" ]] || return 0
    while IFS= read -r line || [[ -n "$line" ]]; do
        line="${line%$'\r'}"
        [[ "$line" =~ ^[[:space:]]*(#|$) ]] && continue
        line="${line#"${line%%[![:space:]]*}"}"
        line="${line#export }"
        [[ "$line" =~ ^([A-Za-z_][A-Za-z0-9_]*)[[:space:]]*=(.*)$ ]] || continue
        key="${BASH_REMATCH[1]}"
        value="${BASH_REMATCH[2]}"
        value="${value#"${value%%[![:space:]]*}"}"
        if [[ "$value" =~ ^\"([^\"]*)\"[[:space:]]*(#.*)?$ ]] || [[ "$value" =~ ^\'([^\']*)\'[[:space:]]*(#.*)?$ ]]; then
            value="${BASH_REMATCH[1]}"
        else
            value="${value%%[[:space:]]#*}"
            value="${value%"${value##*[![:space:]]}"}"
        fi
        case "$value" in ... | https://... | your-existing-bucket) value="" ;; esac
        if [[ -z "${!key:-}" && -n "$value" ]]; then
            export "$key=$value"
        fi
    done < "$file"
}

# ---- policy.json (single source of defaults) ----
declare -gA POLICY=()
policy_load() {
    local file="$1" out k v
    [[ -f "$file" ]] || return 0
    out="$(python3 - "$file" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as fh:
    doc = json.load(fh)
runtime = dict(doc.get("runtime", {}))
runtime["env_files"] = ":".join(doc.get("env_files", [".env"]))
for key, value in runtime.items():
    if value is None:
        continue
    if isinstance(value, bool):
        value = "true" if value else "false"
    print(f"{key}\t{value}")
PY
)" || die "Invalid policy file: ${file}"
    while IFS=$'\t' read -r k v; do
        [[ -n "$k" ]] && POLICY["$k"]="$v"
    done <<< "$out"
}

# setting VAR policy_key default  ->  VAR = environment > policy.json > default
setting() {
    local var="$1" key="$2" default="$3"
    if [[ -z "${!var:-}" ]]; then
        printf -v "$var" '%s' "${POLICY[$key]:-$default}"
    fi
    export "${var?}"
}

need_int() { [[ "$2" =~ ^[0-9]+$ ]] || die "$1 must be a non-negative integer, got '$2'."; }

resolve_settings() {
    setting AWS_PROFILE aws_profile nebius
    setting AWS_DEFAULT_REGION aws_region eu-north1
    setting S3_ENDPOINT s3_endpoint ""
    setting AWS_ADDRESSING_STYLE aws_addressing_style auto
    setting AWS_RETRY_MODE aws_retry_mode standard
    setting AWS_MAX_ATTEMPTS aws_max_attempts 5
    setting AWS_MAX_CONCURRENT_REQUESTS aws_max_concurrent_requests 10
    setting AWS_CLI_CONNECT_TIMEOUT aws_cli_connect_timeout 10
    setting AWS_CLI_READ_TIMEOUT aws_cli_read_timeout 60
    setting NEBIUS_PROFILE nebius_profile course
    setting NEBIUS_AUTH_MODE nebius_auth_mode auto
    setting RUNTIME_STRICT strict false

    [[ "$AWS_DEFAULT_REGION" =~ ^[a-z0-9-]+$ ]] || die "Invalid region: ${AWS_DEFAULT_REGION}"
    if [[ -z "$S3_ENDPOINT" ]]; then
        S3_ENDPOINT="https://storage.${AWS_DEFAULT_REGION}.nebius.cloud"
        export S3_ENDPOINT
    fi
    [[ "$S3_ENDPOINT" == https://* ]] || die "S3_ENDPOINT must start with https://, got '${S3_ENDPOINT}'."
    for v in AWS_PROFILE NEBIUS_PROFILE; do
        [[ "${!v}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die "Invalid ${v}: '${!v}'."
    done
    case "$AWS_ADDRESSING_STYLE" in auto | virtual | path) ;; *) die "AWS_ADDRESSING_STYLE must be auto|virtual|path." ;; esac
    case "$AWS_RETRY_MODE" in standard | adaptive | legacy) ;; *) die "AWS_RETRY_MODE must be standard|adaptive|legacy." ;; esac
    case "$NEBIUS_AUTH_MODE" in auto | service-account | user | none) ;; *) die "NEBIUS_AUTH_MODE must be auto|service-account|user|none." ;; esac
    need_int AWS_MAX_ATTEMPTS "$AWS_MAX_ATTEMPTS"
    need_int AWS_MAX_CONCURRENT_REQUESTS "$AWS_MAX_CONCURRENT_REQUESTS"
    need_int AWS_CLI_CONNECT_TIMEOUT "$AWS_CLI_CONNECT_TIMEOUT"
    need_int AWS_CLI_READ_TIMEOUT "$AWS_CLI_READ_TIMEOUT"
}

# init_context <repo_root>: .env -> policy -> resolved settings. Call once per script.
init_context() {
    local root="$1" spec pattern f
    local -a patterns=()
    POLICY_FILE="${root}/.devcontainer/policy.json"
    policy_load "$POLICY_FILE"
    # Earlier files win over later ones; the real environment wins over all of them.
    spec="${RUNTIME_ENV_FILES:-${POLICY[env_files]:-.env}}"
    IFS=':' read -ra patterns <<< "$spec"
    for pattern in "${patterns[@]}"; do
        while IFS= read -r f; do
            [[ -n "$f" ]] && load_dotenv "$f"
        done < <(compgen -G "${root}/${pattern}" | sort || true)
    done
    resolve_settings
}

# Deterministic probe: activating a profile succeeds only if it exists (and makes it the default).
nebius_activate() { tmo nebius profile activate "$1" >/dev/null 2>&1; }
