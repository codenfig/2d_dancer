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

motion=[];rest=[rig.data.bones[name].matrix_local.inverted() for name in names]
for i in range(36):
    phase=i/36
    theta=2*math.pi*phase
    for side,sg,off in (("L",1,0),("R",-1,.5)):
        f=(phase+off)%1.0
        stride=.85*1.11
        reach=.61*stride/2
        if f<.61:
            step=reach-f*stride;lift=0.
        else:
            u=(f-.61)/.39
            step=-reach+2*reach*u*u*(3-2*u)
            lift=.121*math.sin(math.pi*u)
        rest_foot=rig.data.bones["foot_ik."+side].head_local
        place_ik("foot_ik."+side,rest_foot+Vector((0,-step,lift)),(1,0,0),
                 .13*math.sin(math.pi*f)*(-1 if f>.65 else 1))
        swing=math.sin(theta+off*math.tau)
        place_ik("hand_ik."+side,(sg*(.244+.014*abs(swing)),-.05+.158*swing,.922+.047*abs(swing)),
                 (0,1,0),sg*1.42)
        # Additional forearm bend drives the relaxed forward-and-back swing.
        rot("forearm_fk."+side,(0,0,1),sg*(.18+.25*math.sin(theta+off*math.tau)))
        rot("hand_fk."+side,(0,0,1),sg*.11*math.sin(theta+off*math.tau))
        for finger in ("f_index","f_middle","f_ring","f_pinky"):
            rot(f"{finger}.01.{side}",(0,1,0),sg*.28)
        rot("CTRL_Scarf."+side,(1,0,0),.12*math.sin(theta-sg*.51))
        rot("CTRL_VestHem."+side,(1,0,0),.07*math.sin(theta+off*math.tau))
        rot("CTRL_Eye."+side,(0,0,1),.025*math.sin(theta/2))
    shift("torso",(0,0,.018*math.cos(2*theta)))
    rot("head",(0,0,1),.14+.028*math.sin(theta))
    for j in range(7):
        rot(f"CTRL_Hair_{j+1:02}",(1,0,0),.056*math.sin(theta-.39*j))
    rig.update_tag(refresh={"OBJECT"})
    bpy.context.view_layer.update()
    assert rig.pose.bones["DEF-hand.L"].head.z<1.18
    assert rig.pose.bones["DEF-hand.R"].head.z<1.18
    motion.append(np.asarray([np.array(rig.pose.bones[n].matrix @ inv) for n,inv in zip(names,rest)],dtype="f4"))

np.savez_compressed(ROOT/"adventurer.npz",vertices=np.vstack(lists),triangles=np.asarray(ff,dtype="u4").reshape(-1),
                    motion=np.asarray(motion,dtype="f4"),names=names)
print("Exported",offset,"vertices,",len(ff),"triangles,",len(names),"skin joints, and 36 walk poses.")
