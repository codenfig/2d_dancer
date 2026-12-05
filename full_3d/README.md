# Full 3D lyric video

The 3:10 video follows the 3D singer from the village market across a river
bridge, through the forest, and up to a mountain overlook. It combines the
original recording and karaoke lyrics with four illustrated cutaways.

From the repository root, run:

```bash
bash full_3d/assemble_video.sh
```

The script verifies the checksum of the 720p MP4.

## Render from source

The renderer uses ModernGL with an EGL context. It was verified on Linux with
Mesa, Python 3.12 and FFmpeg with libass and libx264. Assembling the published
MP4 on a Mac requires only Bash and shasum.

From the repository root, install the Python requirements and run:

```bash
python3 -m pip install -r full_3d/requirements.txt
bash full_3d/export.sh
```

The renderer reuses the shared song, street-walk vocal timings and mountain
journey illustrations. The included animation data comes from the Blender
singer. The rendered artwork is sampled at 12 fps and exported at 24 fps.
