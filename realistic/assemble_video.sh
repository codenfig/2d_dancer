#!/usr/bin/env bash
set -euo pipefail

repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$repo"
output=Tomorrow_in_a_Dressing_Gown_Realistic_Lyrics.mp4
expected="$(awk '{print $1}' video.sha256)"
if [[ -f "$output" ]]; then
    shasum -a 256 -c video.sha256
    exit
fi

temporary="$(mktemp "$output.tmp.XXXXXX")"
trap 'rm -f -- "$temporary"' EXIT
cat video_parts/video-part-[0-9][0-9] > "$temporary"
actual="$(shasum -a 256 "$temporary" | awk '{print $1}')"
if [[ "$expected" != "$actual" ]]; then
    printf 'Video checksum mismatch.\n' >&2
    exit 1
fi
mv -n -- "$temporary" "$output"
shasum -a 256 -c video.sha256
