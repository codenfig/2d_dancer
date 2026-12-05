#!/usr/bin/env bash
set -euo pipefail

folder="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$folder"
output=Teal_Adventurer_Rigged.blend
expected="$(awk '{print $1}' model.sha256)"
if [[ ! -e "$output" ]]; then
    temporary="$(mktemp "$output.tmp.XXXXXX")"
    trap 'rm -f -- "$temporary"' EXIT
    cat parts/model-part-[0-9][0-9] > "$temporary"
    actual="$(shasum -a 256 "$temporary" | awk '{print $1}')"
    if [[ "$actual" != "$expected" ]]; then
        printf 'Model checksum mismatch.\n' >&2
        exit 1
    fi
    mv -n -- "$temporary" "$output"
fi
shasum -a 256 -c model.sha256
