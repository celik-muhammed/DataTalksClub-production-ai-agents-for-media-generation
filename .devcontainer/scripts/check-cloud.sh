#!/usr/bin/env bash
# Verify Nebius CLI access, Object Storage and the .env of the notebooks.
# Runs ALL checks, then exits 1 if any failed. WARN never fails: not every notebook needs these values.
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
# The first line with text: `aws` begins its errors with an empty line.
first_line() { printf '%s\n' "$1" | grep -m 1 '[^[:space:]]' | cut -c1-200; }

if ! command -v nebius >/dev/null 2>&1 || ! command -v aws >/dev/null 2>&1; then
    record FAIL tools "nebius and aws must both be on PATH"
    exit 1
fi
record PASS tools "nebius, aws on PATH"

# After an expired login this call waits for a browser. So it gets no input and stops after the timeout.
out="$(tmo nebius iam service-account list --no-browser 2>&1 </dev/null)"; rc=$?
if ((rc == 0)); then
    record PASS nebius "CLI call succeeded (profile ${NEBIUS_PROFILE})"
elif ((rc == 124)); then
    record FAIL nebius "no answer, the login has probably ended: nebius iam whoami --no-browser"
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
        record FAIL s3 "bucket '${BUCKET}': $(first_line "$out")"
    fi
fi

# The notebooks of modules 2 to 4 read this one file, and its values win over the environment.
NOTEBOOK_ENV="02-multi-agent-media-workflows/code/.env"
if [[ -d "${REPO_DIR}/${NOTEBOOK_ENV%/*}" ]]; then
    from_notebooks() (unset "$1"; load_dotenv "${REPO_DIR}/${NOTEBOOK_ENV}"; printf '%s' "${!1:-}")
    bucket="$(from_notebooks BUCKET)"
    if [[ ! -f "${REPO_DIR}/${NOTEBOOK_ENV}" ]]; then
        record WARN notebooks "no ${NOTEBOOK_ENV}: copy .env.example beside it and fill it in"
    elif [[ -n "$bucket" && "$bucket" == "${BUCKET:-}" ]]; then
        record PASS notebooks "the same BUCKET is in ${NOTEBOOK_ENV}"
    else
        record WARN notebooks "BUCKET in ${NOTEBOOK_ENV} is '${bucket}', but checked was '${BUCKET:-}'. Write the right one into both .env files"
    fi
    # Only if there is one. The key itself is never printed and never sent anywhere.
    if [[ -n "$(from_notebooks NEBIUS_API_KEY)" ]]; then
        record PASS api-key "NEBIUS_API_KEY is there (not tested)"
    else
        record WARN api-key "no NEBIUS_API_KEY in ${NOTEBOOK_ENV}: agent and judge need it"
    fi
fi

echo "Reminder: Endpoints and Jobs bill while RUNNING. Check the console for leftovers after failed runs."
((FAILS == 0))
