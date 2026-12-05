# Vevo delivery master

*Tomorrow in a Dressing Gown* is an animated lyric video. This master uses
the existing full 3D cut and removes the opening title. It retains the
karaoke lyrics, the original recording, and the four illustrated cutaways.
The separate teal adventurer Blender model is an editable character asset.

## Assemble on your Mac

Run from the repository root:

```bash
bash vevo_1080p/assemble_video.sh
```

The script joins the parts and checks the exact MP4 against its SHA-256
checksum. The assembled file is approximately 210 MB. Allow room for both
the downloaded parts and the assembled file.

## Specs

- 1920 × 1080, 16:9, progressive 24 fps. The 3D scenes are rendered at
  this resolution. Existing illustrated cutaways are resized to fill frame.
- H.264 High Profile with frame reordering disabled and a target of
  8.5 Mbps, above Vevo’s published 7.5 Mbps HD minimum. Vevo’s preferred
  HD video bitrate is 20 Mbps.
- AAC-LC stereo at 44.1 kHz and 320 kbps CBR.
- Approximately 3:10.

Rebuilding requires Linux with Mesa EGL, the dependencies in the
`full_3d/requirements.txt` file, FFmpeg with libass/libx264, and fdkaac.
Execute `bash vevo_1080p/render_master.sh` from the repository root.

Submission goes through a Vevo distribution partner that accepts lyric
videos. Confirm the rights and the distributor’s specific intake requirements.

[Vevo music video delivery specs](https://support.vevo.com/hc/en-us/articles/360033310854-Music-Video-Specs)
