#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
mkdir -p segments final
bounds=(0 1520 3040 4559)
pids=()
for i in 0 1 2; do
    python render_journey.py --from-frame "${bounds[i]}" --to-frame "${bounds[i+1]}" --out "segments/part-$i.mp4" > "segments/part-$i.log" 2>&1 &
    pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do
    wait "$pid" || failed=1
done
(( failed == 0 )) || exit 1
printf "file 'part-0.mp4'\nfile 'part-1.mp4'\nfile 'part-2.mp4'\n" > segments/concat.txt
ffmpeg -nostdin -v error -y -f concat -safe 0 -i segments/concat.txt -i ../song.mp3 \
    -map 0:v:0 -map 1:a:0 -vf 'settb=1/24,setpts=N' -fps_mode passthrough \
    -c:v libx264 -threads 5 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart \
    final/Tomorrow_in_a_Dressing_Gown_Mountain_Journey.mp4
