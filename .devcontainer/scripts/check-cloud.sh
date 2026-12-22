#!/usr/bin/env bash
# Verify Nebius CLI access and Object Storage. Runs ALL checks, then exits 1 if any failed.
# Usage: check-cloud.sh [--deep]   (--deep: write/read/delete one tiny test object)
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${WORKSPACE_DIR:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
LOG_TAG="cloud"
# shellcheck source=lib.sh
source "${SCRIPT_DIR}/lib.sh" || { echo "cannot load lib.sh" >&2; exit 1; }

DEEP=false
for a in "$@"; do
    case "$a" in --deep) DEEP=true ;; *) die "Unknown argument: $a" ;; esac
done

init_context "$REPO_DIR"

FAILS=0
record() {
    printf '%-5s %-10s %s\n' "$1" "$2" "$3"
    if [[ "$1" == "FAIL" ]]; then FAILS=$((FAILS + 1)); fi
    return 0
}
first_line() { printf '%s' "$1" | head -n 1 | cut -c1-200; }

if ! command -v nebius >/dev/null 2>&1 || ! command -v aws >/dev/null 2>&1; then
    record FAIL tools "nebius and aws must both be on PATH"
    exit 1
fi
record PASS tools "nebius, aws on PATH"

if out="$(tmo nebius iam service-account list 2>&1)"; then
    record PASS nebius "CLI call succeeded (profile ${NEBIUS_PROFILE})"
else
    record FAIL nebius "$(first_line "$out")"
fi

if [[ -z "${BUCKET:-}" ]]; then
    record FAIL s3 "BUCKET is not set (.env or environment)"
elif [[ "$BUCKET" == s3://* || "$BUCKET" == */* ]]; then
    record FAIL s3 "BUCKET must be a bare bucket name, got '${BUCKET}'"
else
    if out="$(tmo aws s3 ls "s3://${BUCKET}" --endpoint-url "$S3_ENDPOINT" 2>&1)"; then
        record PASS s3 "listed s3://${BUCKET}"
        if $DEEP; then
            key=".mediactl-check/$(date -u +%Y%m%dT%H%M%SZ)-$$"
            if printf 'ok' | tmo aws s3 cp - "s3://${BUCKET}/${key}" --endpoint-url "$S3_ENDPOINT" >/dev/null 2>&1 \
                && [[ "$(tmo aws s3 cp "s3://${BUCKET}/${key}" - --endpoint-url "$S3_ENDPOINT" 2>/dev/null)" == "ok" ]]; then
                record PASS s3-rw "write and read round trip"
            else
                record FAIL s3-rw "write/read round trip failed (check permissions)"
            fi
            tmo aws s3 rm "s3://${BUCKET}/${key}" --endpoint-url "$S3_ENDPOINT" >/dev/null 2>&1 || true
        fi
    else
        record FAIL s3 "$(first_line "$out")"
    fi
fi

echo "Reminder: Endpoints and Jobs bill while RUNNING. Check the console for leftovers after failed runs."
((FAILS == 0))
