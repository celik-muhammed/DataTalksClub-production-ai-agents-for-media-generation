#!/usr/bin/env bash
# Idempotently MERGE (never overwrite) the rules this setup needs into the repo's own
# .gitattributes and .gitignore, inside a marked block that is added only once.
set -Eeuo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${WORKSPACE_DIR:-$(cd "${SCRIPT_DIR}/../.." && pwd)}"
BEGIN="# >>> devcontainer-runtime >>>"
END="# <<< devcontainer-runtime <<<"

add_block() { # add_block <file> <line>...
    local file="$1"; shift
    touch "$file"
    if grep -qxF "$BEGIN" "$file"; then
        echo "unchanged: $(basename "$file")"
        return 0
    fi
    # Keep the original file ending intact before appending.
    if [[ -s "$file" && -n "$(tail -c1 "$file")" ]]; then printf '\n' >> "$file"; fi
    { printf '%s\n' "$BEGIN"; printf '%s\n' "$@"; printf '%s\n' "$END"; } >> "$file"
    echo "updated:   $(basename "$file")"
}

add_block "${REPO_DIR}/.gitattributes" \
    "# Bash scripts must keep LF endings or they fail inside the Linux container." \
    "*.sh text eol=lf" \
    ".devcontainer/** text eol=lf"
add_block "${REPO_DIR}/.gitignore" \
    ".env" \
    "credentials*.json" \
    "awscliv2.zip" \
    "aws/"
