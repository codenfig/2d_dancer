#!/usr/bin/env bash
set -euo pipefail

folder="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$folder"
output=Tomorrow_in_a_Dressing_Gown_Nature_and_Dance_4K_UHD.mp4
expected="$(awk '{print $1}' video.sha256)"
if [[ ! -e "$output" ]]; then
    temporary="$(mktemp "$output.tmp.XXXXXX")"
    trap 'rm -f -- "$temporary"' EXIT
    cat video_parts/video-part-[0-9][0-9] > "$temporary"
    actual="$(shasum -a 256 "$temporary" | awk '{print $1}')"
    if [[ "$actual" != "$expected" ]]; then
        printf 'Video checksum mismatch.\n' >&2
        exit 1
    fi
    mv -n -- "$temporary" "$output"
fi
shasum -a 256 -c video.sha256
