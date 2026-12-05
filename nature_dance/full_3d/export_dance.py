"""Bake the adventurer's body controls and export a compact skinned mesh."""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Quaternion, Vector

ROOT=Path(__file__).resolve().parent
rig=bpy.data.objects["Adventurer • Rigify controls"]
scene=bpy.context.scene
scene.frame_set(1)
rig.animation_data_clear()
face=rig.pose.bones["CTRL_Face"]
for name in ("Jaw_Open","Blink_L","Blink_R","Smile","Mouth_O","Mouth_Wide","Brow_Up_L","Brow_Up_R"):
    face[name]=0.
for bone in rig.pose.bones:
    bone.matrix_basis.identity()
for side in ("L","R"):
    rig.pose.bones["upper_arm_parent."+side]["IK_FK"]=0.0
    rig.pose.bones["thigh_parent."+side]["IK_FK"]=0.0
bpy.context.view_layer.update()
collections=[c for c in bpy.data.collections if c.name.startswith(("01 •","02 •","03 •","04 •"))]
objects=[o for c in collections for o in c.objects if o.type=="MESH" and o.vertex_groups]
names=sorted({g.name for o in objects for g in o.vertex_groups if g.name in rig.data.bones})
assert len(names)<=128,len(names)
index={n:i for i,n in enumerate(names)}
lists=[];ff=[];offset=0
for ob in objects:
    # Tiny freckles and individual filaments aren't visible from the route cameras.
    if ob.name.startswith(("Freckle","Hair strand accent","Front fringe filament","Ankle rib","Zipper tooth")):
        continue
    mesh=ob.data
    mesh.calc_loop_triangles()
    keyblocks=mesh.shape_keys.key_blocks if mesh.shape_keys else None
    basis=keyblocks.get("Basis") if keyblocks else None
    transforms=ob.matrix_world.to_3x3()
    rows=[]
    id_groups=[index.get(g.name,0) for g in ob.vertex_groups]
    material=ob.active_material
    rgb=material.diffuse_color[:3] if material else (.5,.42,.33)
    for v in mesh.vertices:
        weights=sorted(v.groups,key=lambda g:g.weight,reverse=True)[:4]
        ww=[g.weight for g in weights]
        jj=[id_groups[g.group] for g in weights]
        wsum=sum(ww)
        if wsum<.00001:
            jj=[index["DEF-spine.006"]];ww=[1.];wsum=1.
        jj += [0]*(4-len(jj));ww += [0.]*(4-len(ww))
        ww=[w/wsum for w in ww]
        def delta(keys):
            point=Vector((0,0,0))
            if keyblocks:
                for name,m in keys:
                    k=keyblocks.get(name)
                    if k:point+=(k.data[v.index].co-basis.data[v.index].co)*m
            return transforms@point
        rows.append((*tuple(ob.matrix_world@v.co),*tuple((transforms@v.normal).normalized()),*rgb,*jj,*ww,
                     *delta([("Jaw_Open",1.),("Smile",.33)]),
                     *delta([("Blink_L",1.),("Blink_R",1.)])))
    lists.append(np.asarray(rows,dtype="f4"))
    ff.extend(tuple(offset+n for n in t.vertices) for t in mesh.loop_triangles)
    offset+=len(rows)

def rot(name,axis,angle):
    bone=rig.pose.bones.get(name)
    if bone is None:return
    q=bone.bone.matrix_local.to_quaternion()
    bone.rotation_mode="QUATERNION"
    bone.rotation_quaternion=q.inverted()@Quaternion(Vector(axis),angle)@q

def shift(name,offset):
    bone=rig.pose.bones[name]
    bone.location=bone.bone.matrix_local.to_3x3().inverted()@Vector(offset)

def place_ik(name,target,axis,angle):
    bone=rig.pose.bones[name]
    base=bone.bone.matrix_local.copy()
    matrix=Quaternion(Vector(axis),angle).to_matrix().to_4x4() @ base
    matrix.translation=Vector(target)
    bone.matrix=matrix

motion=[]
rest=[rig.data.bones[name].matrix_local.inverted() for name in names]
for i in range(72):
    phrase=i/72
    beat=phrase*4
    theta=2*math.pi*beat
    sway=math.sin(math.pi*beat)
    lift=max(0.,math.sin(theta))
    clap=max(0.,math.cos(theta+.32))**4
    for side,sg,off in (("L",1,0),("R",-1,.5)):
        f=(beat/2+off)%1.0
        landing=math.sin(math.tau*f)
        hop=.12*max(0.,landing)
        fw=.107*landing
        rest_foot=rig.data.bones["foot_ik."+side].head_local
        place_ik("foot_ik."+side,rest_foot+Vector((sg*.12+sg*.080*landing,-fw,hop)),(1,0,0),.12*landing)
        accent=math.sin(theta/2+off*math.tau)
        hand=(sg*(.38-.29*clap+.07*accent),-.24-.21*clap+.04*accent,1.10+.47*(.5+.5*accent)+.09*lift)
        place_ik("hand_ik."+side,hand,(0,1,0),sg*.50-.35*accent)
        rot("CTRL_Scarf."+side,(1,0,0),.18*math.sin(theta-sg*.51))
        rot("CTRL_VestHem."+side,(1,0,0),.16*math.sin(theta+off*math.tau))
    shift("torso",(.11*sway,0,.048*math.cos(theta)-.036))
    rot("head",(0,0,1),.27*sway)
    for j in range(7):
        rot(f"CTRL_Hair_{j+1:02}",(1,0,0),.10*math.sin(theta-.39*j))
    rig.update_tag(refresh={"OBJECT"})
    bpy.context.view_layer.update()
    motion.append(np.asarray([np.array(rig.pose.bones[n].matrix @ inv) for n,inv in zip(names,rest)],dtype="f4"))
np.savez_compressed(ROOT/"dancer.npz",motion=np.asarray(motion,dtype="f4"),names=names)
print("Baked 72 dance poses for a beat-synchronized four-beat phrase.")
