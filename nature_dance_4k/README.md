# 4K UHD Nature & Dance edition

This 3:10 export renders the Nature & Dance edit at 3840 × 2160. The same
recording, karaoke lyrics, overhead shots, wildlife, and dance sequences are
included. The animation is sampled at 12 fps and delivered in a 24 fps BT.709
H.264 stream with stereo AAC audio.

From the repository root:

```bash
bash nature_dance_4k/assemble_video.sh
```

The script assembles the 596 MB MP4 and verifies the SHA-256 checksum. Allow
space for the Git objects, checked-out parts, and the assembled file.

To render from source, use Linux with Mesa EGL, FFmpeg with libass/libx264,
and the Python packages in `full_3d/requirements.txt`. Run
`bash nature_dance_4k/export.sh`. The UHD recipe reuses the shared
`nature_dance` geometry, animation data, and asset textures.

See [Asset credits](../nature_dance/Asset_Credits.txt).
