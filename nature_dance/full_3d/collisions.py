"""Bake Bullet capsule sweeps for the complete Nature & Dance timeline."""
from dataclasses import dataclass
import math

import numpy as np
from panda3d.bullet import BulletBoxShape, BulletCapsuleShape, BulletRigidBodyNode, BulletWorld, ZUp
from panda3d.core import BitMask32, NodePath, Point3, TransformState, Vec3

import world
from collision_tracks import END, HZ, moving_objects

MARGIN=.043


@dataclass(frozen=True)
class Actor:
    radius: float
    height: float
    speed: float


ACTORS={
    "hero":Actor(.40,1.98,1.35),
    "market-0":Actor(.34,1.85,.89),"market-1":Actor(.34,1.85,.92),"market-2":Actor(.36,1.95,.89),
    "bridge":Actor(.33,1.83,.67),"hiker":Actor(.33,1.83,.96),
    "dancer-0":Actor(.58,1.90,.91),"dancer-1":Actor(.58,1.90,.91),
    "fox-0":Actor(.56,1.13,1.08),"fox-1":Actor(.56,1.13,1.80),
}


def goals(t,location):
    hero,_=location(t)
    yield "hero",tuple(hero),0.
    if 27<t<63:
        for i in range(3):
            x=-43+8*i+(.24 if i%2==0 else -.36)*(t-32)
            yield f"market-{i}",(x,world.route_y(x)+(.93 if i%2 else 1.49),world.climb(x)+.04),math.pi if i%2 else 0.
    if 75<t<101:
        x=-2.19;yield "bridge",(x,.74,world.climb(x)+.05),0.
    if 149<t<174:
        x=location(158.7)[0][0]+1.5+max(0,t-161.3)*.60
        yield "hiker",(x,world.route_y(x)+1.,world.climb(x)+.025),math.pi if t<161.3 else 0.
    for i,(start,end,x0,lane) in enumerate(((32,52,-36.5,1.12),(151,168,64.7,1.66))):
        if start<=t<end:
            x=x0+.51*(t-start)
            yield f"dancer-{i}",(x,world.route_y(x)+lane,world.climb(x)+.025),0.
    if 84<t<102:
        x=4.5+.69*(t-84);y=2.4+.47*math.sin(t*.41)
        yield "fox-0",(x,y,world.terrain(x,y)+.024),0.
    if 113<t<134:
        x=21.+1.32*(t-113);y=2.31+.72*math.sin(t*.45)
        yield "fox-1",(x,y,world.terrain(x,y)+.028),0.


class CollisionBake:
    def __init__(self,geometry,location):
        self.world=BulletWorld()
        self.location=location
        self.keep=[]
        for name,x,y,z,dx,dy,dz in geometry:
            body,node=self.body(name,BulletBoxShape(Vec3(dx/2,dy/2,dz/2)))
            node.setPos(x,y,z)
            self.world.attachRigidBody(body)
            self.keep.append(node)
        self.shells={}
        self.exact={}
        self.handles={}
        for name,spec in ACTORS.items():
            self.shells[name]=self.capsule(spec.radius+MARGIN,spec.height)
            self.exact[name]=self.capsule(spec.radius,spec.height)
            self.handles[name]=self.body(name,self.exact[name])
        self.contacts={}
        self.maximum_penetration=0.
        self.positions=self.generate()

    @staticmethod
    def capsule(radius,height):
        return BulletCapsuleShape(radius,max(.01,height-2*radius),ZUp)

    def body(self,name,shape):
        body=BulletRigidBodyNode(name)
        body.addShape(shape)
        return body,NodePath(body)

    @staticmethod
    def floor(name,x,y):
        return world.terrain(x,y)+.026 if name.startswith("fox") else world.climb(x)+(.043 if abs(x)<5.05 else .025)

    def anchor(self,name,pos):
        return Point3(float(pos[0]),float(pos[1]),float(pos[2]+ACTORS[name].height/2))

    def move_proxy(self,name,pos):
        b,n=self.handles[name]
        n.setPos(self.anchor(name,pos))
        self.world.attachRigidBody(b)

    def hit(self,name,start,end):
        return self.world.sweepTestClosest(self.shells[name],
            TransformState.makePos(self.anchor(name,start)),
            TransformState.makePos(self.anchor(name,end)),BitMask32.allOn())

    def clear(self,name,pos):
        body,node=self.handles[name]
        node.setPos(self.anchor(name,pos))
        collisions=self.world.contactTest(body).getContacts()
        for contact in collisions:
            if contact.getManifoldPoint().getDistance() < .003:
                return False
        return True

    def candidate(self,name,x,y):
        return np.array((x,y,self.floor(name,x,y)),dtype="f8")

    def spawn(self,name,goal):
        for dx,dy in ((0,0),(0,-.28),(0,.28),(-.3,0),(.3,0),(0,-.58),(0,.58),(0,-.90),(0,.92),(0,-1.27),(-.85,-.48),(.85,-.48),(0,1.44)):
            pos=self.candidate(name,goal[0]+dx,goal[1]+dy)
            if self.clear(name,pos):
                return pos
        return None

    def next_position(self,name,prev,goal):
        if name=="hero" and 37.4<goal[0] and 37.7<prev[0]<40.26:
            # An approach, a parallel pass, then a return to the trail center.
            x=38.05 if prev[0]<37.95 and prev[1]<.32 else 40.31
            goal=self.candidate(name,x,world.route_y(x)+1.15)
        d=goal[:2]-prev[:2]
        mag=float(np.linalg.norm(d))
        if mag<.001:
            return prev
        direction=d/mag
        # Look ahead at roughly a third of a second of travel.
        look=min(mag,.38)
        ahead=self.candidate(name,*(prev[:2]+direction*look))
        obstruction=self.hit(name,prev,ahead)
        touch=obstruction.hasHit()
        if touch:
            obstacle=obstruction.getNode().getName()
            self.contacts[(name,obstacle)]=self.contacts.get((name,obstacle),0)+1
        stride=min(ACTORS[name].speed/HZ,mag)
        scores=[]
        for angle in ((0,-35,35,-64,64,-90,90,-113,113) if touch else (0,)):
            an=math.radians(angle)
            c,s=math.cos(an),math.sin(an)
            steer=np.array((c*direction[0]-s*direction[1],s*direction[0]+c*direction[1]))
            point=self.candidate(name,*(prev[:2]+steer*stride))
            if self.hit(name,prev,point).hasHit() or not self.clear(name,point):
                continue
            test=self.candidate(name,*(point[:2]+steer*min(.24,look)))
            free=not self.hit(name,point,test).hasHit()
            score=np.dot(steer,direction)+(.71 if free else 0)
            # Prefer passing on the pedestrian side, away from the motor lane.
            score-=.07*abs(point[1]-world.route_y(point[0]))
            scores.append((score,point))
        return max(scores,key=lambda x:x[0])[1] if scores else prev

    def generate(self):
        count=END*HZ+1
        data={name:np.full((count,5),np.nan,dtype="f4") for name in ACTORS}
        prev={}
        travel={name:0. for name in ACTORS}
        bearing={}
        physical={}
        for tick in range(count):
            t=tick/HZ
            want={name:(np.asarray(pos,dtype="f8"),angle) for name,pos,angle in goals(t,self.location)}
            # Resynchronize each dynamic proxy with the sweep's current time sample.
            for body in physical.values():self.world.removeRigidBody(body)
            physical={}
            for name,x,y,z,dx,dy,dz in moving_objects(t,self.location):
                body,node=self.body(name,BulletBoxShape(Vec3(dx/2,dy/2,dz/2)))
                node.setPos(x,y,z);self.world.attachRigidBody(body);physical[name]=body
            for name in set(prev)-set(want):
                self.world.removeRigidBody(self.handles[name][0]);prev.pop(name);bearing.pop(name)
            for name,(goal,angle) in want.items():
                last=prev.get(name)
                if last is not None:self.world.removeRigidBody(self.handles[name][0])
                nxt=self.spawn(name,goal) if last is None else self.next_position(name,last,goal)
                if nxt is None:
                    continue
                # If a moving obstacle has occupied the prior position, recover locally.
                if not self.clear(name,nxt):
                    nxt=self.spawn(name,nxt)
                    if nxt is None:
                        raise RuntimeError(f"{name}: unsafe pose at {t:.3f}s")
                if last is not None:
                    delta=nxt[:2]-last[:2]
                    length=float(np.linalg.norm(delta))
                    travel[name]+=length
                    if length>.001:
                        target=math.atan2(delta[1],delta[0])
                        diff=(target-bearing[name]+math.pi)%math.tau-math.pi
                        bearing[name]+=max(-.085,min(.085,diff))
                else:
                    bearing[name]=angle
                self.move_proxy(name,nxt)
                prev[name]=nxt
                data[name][tick]=[*nxt,travel[name],bearing[name]]
            # Test simultaneous final poses independently of the preceding sweeps.
            for name in prev:
                b,_=self.handles[name]
                for item in self.world.contactTest(b).getContacts():
                    depth=-item.getManifoldPoint().getDistance()
                    self.maximum_penetration=max(self.maximum_penetration,depth)
                    if depth>.004:
                        other=item.getNode1() if item.getNode0()==b else item.getNode0()
                        raise RuntimeError(f"{name} penetrates {other.getName()} by {depth:.3f}m at {t:.3f}s")
        return data

