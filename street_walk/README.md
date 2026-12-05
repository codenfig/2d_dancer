# Street-walk lyric edition

This 3:10 cut follows the singer along a continuous street from the first
house to the gate. It includes 15 illustrated thought bubbles and 60 karaoke
lyric cues. Mouth shapes use estimated word timings in the supplied recording.

From the repository root, assemble and verify the finished video:

```bash
bash street_walk/assemble_video.sh
```

The MP4 is written to `street_walk/Tomorrow_in_a_Dressing_Gown_Street_Walk.mp4`.

To render from source, install the Python dependencies from the repository
root and use FFmpeg with libass, libx264 and AAC support. Run
`python street_walk/render_street.py` from the repository root. The renderer
uses the shared `song.mp3`, the street backdrop, and the adjustable lyric and
vocal timing tracks in this folder.
