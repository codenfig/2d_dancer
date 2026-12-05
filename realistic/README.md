# Cinematic lyric edition

The original 2D dancer is composited over four textured backdrops. The edit
adds gentle camera movement, contact shadows and 60 timed karaoke cues.
Lyrics were transcribed from the sung recording and reviewed against a second
pass. Use the editable ASS track to correct any remaining transcription or
timing differences.

From the repository root, assemble the published 720p MP4:

```bash
bash realistic/assemble_video.sh
```

To render again, follow the Python environment instructions in the main
README and run `python realistic/render_realistic.py`. The render requires
FFmpeg with libass and libx264. It takes its soundtrack from the repository's
`song.mp3`. Use `--clean` to omit the lyric overlay.
