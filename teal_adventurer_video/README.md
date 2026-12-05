# Teal adventurer lyric video

The new rigged 3D adventurer leads the full 3:10 music video. Illustrated thought
bubbles follow him and show the objects mentioned in the lyrics. The master
includes the original soundtrack and on-screen karaoke lyrics.

## Assemble and watch

From the repository root, run:

```bash
bash teal_adventurer_video/assemble_video.sh
```

The script verifies the MP4 against its SHA-256 checksum. The file is
approximately 275 MB, encoded at 2560×1440. Movement was sampled at 12 fps
and delivered in a 24 fps video stream.

## Render from source

The renderer was tested on Linux with Mesa EGL, FFmpeg with libass and libx264,
and the Python packages listed in `full_3d/requirements.txt`. From the
repository root, run `bash teal_adventurer_video/export.sh`.

The folder contains the exported skin and gait data from the editable
`teal_adventurer` rig. To rebuild that animation data, assemble the model and
run Blender in background mode with `export_adventurer.py`. The renderer uses
the shared recording, lyric timings, and mountain journey illustrations.
