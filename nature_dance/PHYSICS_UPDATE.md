# Nature & Dance character collisions

These files update the Nature & Dance and 4K render sources in `codenfig/2d_dancer`. The repository includes a shared baked collision track for the full 3:10 song.

The lead singer, background pedestrians, dancers and foxes use swept Bullet body capsules. Buildings, trees, bridge rails, boulders, market stalls, fences and signs use static collider proxies. Cars, the delivery robot and the other ground characters are moving obstacles. Movement steers around a blocked route when there is room, or stops at the obstruction. A trail boulder demonstrates a planned sidestep around 2:03. The renderer ties the walk cycle to traveled distance.

## Render and rebake

For the full UHD version, run the existing `bash nature_dance_4k/export.sh` on a machine with an EGL OpenGL context and the project's Python and FFmpeg dependencies. Output is written to `nature_dance_4k/final/`. The song and karaoke overlays come from the existing checkout.

The packaged tracks can play without the physics dependency. To regenerate tracks after editing routes or obstacles, install Panda3D and run:

```sh
python -m pip install panda3d==1.10.16
python nature_dance/full_3d/bake_collisions.py
```

If you changed the geometry, clear the generated `world_collision.npz` caches in both render folders before rendering again. The printed validation report records the collider count, detected penetrations and blocked sweeps. Physics envelopes cover character bodies. Fine contact for fingers, hair and individual clothing folds is outside this bake.
