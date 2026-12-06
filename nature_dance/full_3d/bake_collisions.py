"""Regenerate the shared physics bake after changing geometry or routes."""
import json
from pathlib import Path

import numpy as np

import render
import world
from collisions import CollisionBake

root=Path(__file__).resolve().parent
world.make_world()
bake=CollisionBake(world.COLLIDERS,render.location)
np.savez_compressed(root/"collision_tracks.npz",**bake.positions)
print(json.dumps({
    "colliders":len(world.COLLIDERS),
    "maximum_detected_penetration_m":bake.maximum_penetration,
    "actors":{name:int(np.isfinite(rows[:,0]).sum()) for name,rows in bake.positions.items()},
    "blocked_sweeps":{f"{name} / {obstacle}":count for (name,obstacle),count in sorted(bake.contacts.items())},
},indent=2))
