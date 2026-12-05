#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export PYTHONPATH="$PWD/full_3d/deps${PYTHONPATH:+:$PYTHONPATH}"
export EGL_PLATFORM=surfaceless LP_NUM_THREADS=2
export TOMORROW_WIDTH=2560 TOMORROW_HEIGHT=1440 TOMORROW_FPS=12
mkdir -p final segments
pids=()
for group in 0 1 2; do
    start=$((group*760))
    end=$((start+760))
    python full_3d/render.py --start "$start" --end "$end" --out "segments/part-$group.mp4" > "segments/part-$group.log" 2>&1 &
    pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
(( failed == 0 )) || exit 1
printf "file 'part-0.mp4'\nfile 'part-1.mp4'\nfile 'part-2.mp4'\n" > segments/list.txt
v=final/Tomorrow_in_a_Dressing_Gown_Nature_and_Dance_1440p.mp4
ffmpeg -nostdin -v error -y -f concat -safe 0 -i segments/list.txt -i ../song.mp3 \
    -map 0:v:0 -map 1:a:0 -vf 'settb=1/12,setpts=N,fps=24,fade=t=in:st=0:d=0.45,fade=t=out:st=187.6:d=2.3,ass=../street_walk/lyrics.ass' \
    -t 189.949 -c:v libx264 -threads 6 -preset fast -crf 18 -pix_fmt yuv420p \
    -c:a aac -b:a 256k -movflags +faststart "$v"
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,channels,duration:format=duration,size -of compact "$v"
ffmpeg -v error -xerror -i "$v" -f null -
