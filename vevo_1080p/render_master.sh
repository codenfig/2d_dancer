#!/usr/bin/env bash
set -euo pipefail
folder="$(cd -- "$(dirname -- "$0")" && pwd)"
cd -- "$folder"
export EGL_PLATFORM=surfaceless LP_NUM_THREADS="${LP_NUM_THREADS:-2}"
export TOMORROW_WIDTH=1920 TOMORROW_HEIGHT=1080 TOMORROW_FPS=24
mkdir -p segments
pids=()
for group in 0 1 2; do
    start=$((group * 1520))
    end=$((start + 1520))
    if (( group == 2 )); then end=4559; fi
    python ../full_3d/render.py --start "$start" --end "$end" --out "segments/vevo-$group.mp4" > "segments/vevo-$group.log" 2>&1 &
    pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
(( failed == 0 )) || exit 1
ffmpeg -nostdin -v error -y -i ../song.mp3 -ar 44100 -ac 2 -c:a pcm_s24le segments/soundtrack.wav
fdkaac -b 320 -m 0 --gapless-mode 2 -o segments/soundtrack.m4a segments/soundtrack.wav
printf "file 'vevo-0.mp4'\nfile 'vevo-1.mp4'\nfile 'vevo-2.mp4'\n" > segments/list.txt
ffmpeg -nostdin -v error -y -f concat -safe 0 -i segments/list.txt -i segments/soundtrack.m4a \
    -map 0:v:0 -map 1:a:0 \
    -vf 'settb=1/24,setpts=N,scale=in_color_matrix=bt601:out_color_matrix=bt709,fade=t=in:st=0:d=0.55,fade=t=out:st=187.6:d=2.3,ass=lyrics.ass,setsar=1' \
    -r 24 -fps_mode cfr -c:v libx264 -threads 5 -preset fast -profile:v high -bf 0 -pix_fmt yuv420p \
    -b:v 8500k -minrate 8500k -maxrate 8500k -bufsize 17000k -x264-params nal-hrd=cbr:force-cfr=1 \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
    -c:a copy -movflags +faststart Tomorrow_in_a_Dressing_Gown_Vevo_1080p.mp4
