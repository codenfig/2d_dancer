#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "$0")" && pwd)"
cd -- "$root"
export LP_NUM_THREADS="${LP_NUM_THREADS:-2}"
mkdir -p segments final
bounds=(0 760 1520 2280)
pids=()
for j in 0 1 2; do
    python render.py --start "${bounds[j]}" --end "${bounds[j+1]}" --out "segments/clip-$j.mp4" > "segments/clip-$j.log" 2>&1 &
    pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
(( failed == 0 )) || exit 1
printf "file 'clip-0.mp4'\nfile 'clip-1.mp4'\nfile 'clip-2.mp4'\n" > segments/list.txt
ffmpeg -nostdin -v error -y -f concat -safe 0 -i segments/list.txt -i ../song.mp3 \
    -map 0:v:0 -map 1:a:0 -vf 'settb=1/12,setpts=N,fps=24,fade=t=in:st=0:d=0.55,fade=t=out:st=187.6:d=2.3,ass=credits.ass' \
    -t 189.949 -c:v libx264 -threads 5 -preset fast -crf 18 -pix_fmt yuv420p \
    -c:a aac -b:a 256k -movflags +faststart final/Tomorrow_in_a_Dressing_Gown_Full_3D.mp4
