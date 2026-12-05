"""Textured needle cards, animated wildlife and rigged vehicle playback."""
import math
from pathlib import Path
import moderngl
import numpy as np
from PIL import Image

PV='''#version 330
in vec3 vp;in vec2 uv_in;in float wind;in float tint_in;
uniform mat4 camera;uniform mat4 lightSpace;uniform float seconds;
out vec2 uv;out vec3 pos;out vec4 shadow_position;out float tint;
void main(){
 vec3 p=vp;
 p.xy+=wind*vec2(sin(p.x*.92+p.y*.39+seconds*2.1),.62*cos(p.x*.53+seconds*1.63));
 uv=uv_in;pos=p;tint=tint_in;shadow_position=lightSpace*vec4(p,1.);
 gl_Position=camera*vec4(p,1.);
}'''
PF='''#version 330
in vec2 uv;in vec3 pos;in vec4 shadow_position;in float tint;
uniform sampler2D needles;uniform sampler2DShadow shadowMap;uniform vec3 eye;
out vec4 frag;
void main(){
 vec4 a=texture(needles,uv);
 if(a.a<.47)discard;
 vec3 q=shadow_position.xyz/shadow_position.w*.5+.5;
 float s=texture(shadowMap,vec3(q.xy,q.z-.00085));
 vec3 c=pow(a.rgb,vec3(2.0))*vec3(.72,1.11,.73)*(.52+.53*s)*tint;
 float h=1.-exp(-max(length(pos-eye)-11.,0.)*.0055);
 c=mix(c,vec3(.52,.63,.71),h*.87);
 frag=vec4(pow(clamp(c/(.74+.66*c),0.,1.),vec3(.49)),1.);
}'''

class Nature:
    def __init__(self,r,needles,path):
        self.r=r
        ctx=r.ctx
        self.needle_shader=ctx.program(vertex_shader=PV,fragment_shader=PF)
        vb=ctx.buffer(needles.tobytes())
        self.needles=ctx.vertex_array(self.needle_shader,[(vb,"3f 2f 1f 1f","vp","uv_in","wind","tint_in")])
        color=Image.open(path/"twig.jpg").convert("RGBA")
        color.putalpha(Image.open(path/"twig_alpha.png").convert("L"))
        # Isolate the upright needle sprig from the original pine atlas.
        color=color.crop((11,23,238,468)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        self.tex=ctx.texture(color.size,4,color.tobytes())
        self.tex.build_mipmaps()
        self.tex.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
        self.tex.repeat_x=False;self.tex.repeat_y=False
        car=np.load(path/"car.npz")
        self.car=r.vao(car["mesh"]);self.wheels=car["wheels"]
        self.foxes=[[r.vao(frame) for frame in cycle] for cycle in np.load(path/"fox.npz")["poses"]]

    def leaves(self,cam,eye,t):
        from render import mbytes
        self.tex.use(2)
        self.needle_shader["needles"].value=2
        self.needle_shader["shadowMap"].value=0
        self.needle_shader["camera"].write(mbytes(cam))
        self.needle_shader["lightSpace"].write(mbytes(self.r.light))
        self.needle_shader["eye"].value=tuple(eye)
        self.needle_shader["seconds"].value=t
        self.needles.render()

    def vehicle(self,x,y,z,heading,rolling,speed,paint):
        r=self.r
        q=np.eye(4,dtype="f4")
        c,s=math.cos(heading),math.sin(heading)
        q[:2,:2]=((c,-s),(s,c))
        q[:3,3]=(x,y,z)
        poses=[q]
        phase=-rolling*speed/.316
        for center in self.wheels:
            c,s=math.cos(phase),math.sin(phase)
            spin=np.eye(4,dtype="f4")
            spin[1:3,1:3]=((c,-s),(s,c))
            spin[:3,3]=center-spin[:3,:3]@center
            poses.append(q@spin)
        r.pose(np.asarray(poses))
        r.shader["vehiclePaint"].value=paint
        self.car.render()

    def fox(self,index,progress,x,y,z,angle):
        seq=self.foxes[index]
        img=seq[int(progress*len(seq))%len(seq)]
        self.r.static_actor(img,(x,y,z),angle)
