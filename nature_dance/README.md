# Nature & Dance edition

The 3:10 lyric video adds overhead views, textured pines with animated branches,
moving hatchbacks, animated foxes and birds, and a second character who dances
in two sections. The original song, karaoke lyrics, and thought bubbles remain.

Run from the repository root:

```bash
bash nature_dance/assemble_video.sh
```

The script assembles and checksum-verifies the 2560×1440 MP4. The file is
approximately 419 MB. On a Mac, allow space for the Git objects, checked-out
parts, and the assembled file.

To render from source, use Linux with Mesa EGL, FFmpeg with libass and libx264,
and the Python dependencies listed in `full_3d/requirements.txt`. Run
`bash nature_dance/export.sh` from the repository root. Source animation is sampled
at 12 fps and the video is delivered at 24 fps.

See [Asset_Credits.txt](Asset_Credits.txt) for the pine textures, hatchback, and
fox model and animation credits.
