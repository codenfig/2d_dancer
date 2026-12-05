# Mountain journey lyric edition

The 3:10 cut follows the original singer through a village market, across a
river bridge, along a forest trail and up to a mountain overlook. It includes
karaoke lyrics, four full-frame lyric illustrations and animated technology
encounters along the route.

From the repository root, assemble and verify the finished 720p MP4:

```bash
bash mountain_journey/assemble_video.sh
```

The MP4 is written beside the script. To render from source, install the
dependencies in the root requirements file and run
`bash mountain_journey/export.sh` with FFmpeg built with libass and libx264.
The renderer uses the shared song and street-walk lyric and vocal timing files.
