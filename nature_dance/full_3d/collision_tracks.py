"""Shared playback data for both Nature & Dance renderers."""
import numpy as np

import world

HZ=48
END=190


class CollisionTracks:
    def __init__(self,path):
        with np.load(path) as archive:
            self.positions={name:archive[name] for name in archive.files}

    def pose(self,name,t):
        samples=self.positions[name]
        index=min(len(samples)-1,max(0,round(t*HZ)))
        row=samples[index]
        if not np.isfinite(row[0]):
            return None
        return row[:3],float(row[3]),float(row[4])


def moving_objects(t,location):
    if 3<t<43:
        x=-81+1.43*(t-3);yield ("car-0",x,world.route_y(x)-5.10,world.climb(x)+.75,4.26,2.03,1.55)
    if 21<t<57:
        x=-25-1.15*(t-21);yield ("car-1",x,world.route_y(x)-2.94,world.climb(x)+.75,4.26,2.03,1.55)
    if 27<t<63:
        x=location(57.3)[0][0]+1.2+.36*max(0,t-58.)
        yield ("robot",x,world.route_y(x)-.78,world.climb(x)+.38,.76,.58,.78)


