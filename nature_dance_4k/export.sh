#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export EGL_PLATFORM=surfaceless LP_NUM_THREADS=2
export TOMORROW_WIDTH=3840 TOMORROW_HEIGHT=2160 TOMORROW_FPS=12
mkdir -p final segments
pids=()
for group in 0 1 2; do
    start=$((group * 760))
    python full_3d/render.py --start "$start" --end "$((start+760))" --out "segments/uhd-$group.mp4" > "segments/uhd-$group.log" 2>&1 &
    pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
(( failed == 0 )) || exit 1
for i in 0 1 2; do
    frames="$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "segments/uhd-$i.mp4")"
    expected=1520
    if (( i == 2 )); then expected=1519; fi
    [[ "$frames" == "$expected" ]] || { printf 'Segment %s has %s frames. Expected %s.\n' "$i" "$frames" "$expected" >&2; exit 1; }
done
printf "file 'uhd-0.mp4'\nduration 63.333333333\nfile 'uhd-1.mp4'\nduration 63.333333333\nfile 'uhd-2.mp4'\n" > segments/concat.txt
v=final/Tomorrow_in_a_Dressing_Gown_Nature_and_Dance_4K_UHD.mp4
ffmpeg -nostdin -v error -y -f concat -safe 0 -i segments/concat.txt -i ../song.mp3 \
    -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 320k -movflags +faststart "$v"
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,channels,duration,color_space:format=duration,size -of compact "$v"
ffmpeg -v error -xerror -i "$v" -f null - 2> final/decode.log
[[ ! -s final/decode.log ]]
