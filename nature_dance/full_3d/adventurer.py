"""Draw the skinned hero and lyric-synchronized thought illustrations."""
import bisect
import math
import re
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERO_VS='''#version 330
in vec3 vp;in vec3 vn;in vec3 vc;in vec4 joint;in vec4 weight;in vec3 jaw;in vec3 lid;
uniform mat4 camera;uniform mat4 lightSpace;uniform mat4 skin[96];uniform mat4 placement;
uniform float speech;uniform float blink;uniform float dancerStyle;
out vec3 position;out vec3 normal;out vec3 color;out vec4 lightPosition;flat out int surface;
void main(){
  mat4 rig=skin[int(joint.x)]*weight.x+skin[int(joint.y)]*weight.y
          +skin[int(joint.z)]*weight.z+skin[int(joint.w)]*weight.w;
  bool hair=vp.z>1.76&&vc.r>.16&&vc.r>vc.g*1.55&&vc.b<.15;
  vec3 rest=vp;
  if(dancerStyle>.5&&hair)rest.z-=max(0.,rest.z-1.87)*.32;
  vec4 p=placement*rig*vec4(rest+jaw*speech+lid*blink,1);
  normal=normalize(mat3(placement)*mat3(rig)*vn);
  position=p.xyz;
  vec3 c=vc;
  if(dancerStyle>.5){
     if(hair)c*=vec3(.27,.23,.32);
     else if(vc.g>vc.r*1.75 && vc.b>vc.r*1.65)c=vec3(.43,.097,.165)+(vc.g-.16)*.28;
     else if(vc.r>vc.g*2.1 && vc.g<.38 && vc.b<.10)c=vec3(.63,.37,.060);
     else if(vc.r>vc.g*1.4 && vc.g>.17 && vc.b<.14)c*=vec3(.69,.77,.77);
     else if(vc.r>vc.g*1.8 && vc.b<.075)c*=vec3(.38,.44,.68);
  }
  color=c;surface=4;lightPosition=lightSpace*p;gl_Position=camera*p;
}'''

BUBBLE_VS='''#version 330
uniform vec4 rect;
out vec2 uv;
void main(){
    vec2 q[4]=vec2[4](vec2(0,0),vec2(1,0),vec2(0,1),vec2(1,1));
    uv=q[gl_VertexID];
    gl_Position=vec4(rect.xy+rect.zw*uv,0,1);
}'''
BUBBLE_FS='''#version 330
uniform sampler2D art;
uniform float opacity;
in vec2 uv;out vec4 frag;
void main(){vec4 a=texture(art,uv);frag=vec4(a.rgb,a.a*opacity);}
'''

CUES=[
    (1.64,14.77,"fridge"),(15.58,22.50,"toaster"),(22.51,28.73,"kettle"),
    (31.98,37.55,"phone"),(45.60,51.42,"robot"),(51.44,54.59,"shoes"),(54.60,58.93,"lamp"),
    (65.94,78.94,"plant"),(79.0,92.96,"sofa"),(93.83,102.20,"drone"),
    (109.73,116.28,"robot"),(116.78,119.00,"shoes"),(119.01,123.34,"lamp"),(130.58,133.57,"spoon"),
    (133.64,136.55,"socks"),(137.04,143.42,"hologram"),
    (144.10,156.95,"glasses"),(160.62,164.11,"breakfast"),
    (164.12,165.95,"shoes"),(165.96,167.59,"lamp"),(173.54,186.90,"toaster"),
]

def illustrations(source,plain):
    with Image.open(source/"mountain_journey"/"imagined.png") as sheet:
        cx,cy=sheet.width//2,sheet.height//2
        illustrated=dict(zip(("fridge","toaster","robot","drone"),
              [sheet.crop(b).convert("RGB") for b in ((0,0,cx-2,cy-2),(cx+2,0,sheet.width,cy-2),
               (0,cy+2,cx-2,sheet.height),(cx+2,cy+2,sheet.width,sheet.height))]))
    for name in dict.fromkeys(k for _,_,k in CUES):
        if name in ("lamp","spoon","breakfast"):
            art=plain("device").resize((620,410),Image.Resampling.LANCZOS)
            draw=ImageDraw.Draw(art)
            if name=="lamp":
                draw.line((300,110,300,260),fill="#604760",width=13)
                draw.ellipse((230,246,374,274),fill="#85688b",outline="#61445e",width=5)
                draw.polygon([(258,81),(344,81),(386,171),(217,171)],fill="#edab67",outline="#61445e")
                draw.ellipse((259,153,347,190),fill="#ffdfa0")
                draw.rounded_rectangle((386,114,465,189),radius=14,fill="#a8ccbc",outline="#61445e",width=5)
                draw.line((407,151,432,169,453,136),fill="#465972",width=7)
            elif name=="spoon":
                draw.ellipse((243,59,368,200),fill="#ad99bb",outline="#61445e",width=6)
                draw.rounded_rectangle((291,186,321,278),radius=13,fill="#ad99bb",outline="#61445e",width=5)
                draw.rounded_rectangle((265,88,350,153),radius=8,fill="#4d566d")
                draw.line((276,134,293,117,310,132,335,107),fill="#b4f1cf",width=5)
            else:
                draw.ellipse((177,186,410,257),fill="#b49cbb",outline="#61445e",width=5)
                draw.ellipse((203,195,384,237),fill="#eed9e6")
                draw.ellipse((253,196,329,235),fill="#edb14d")
                draw.ellipse((260,200,292,224),fill="#ffdb75")
                draw.rounded_rectangle((245,80,334,162),radius=16,fill="#88b4ab",outline="#61445e",width=5)
                for x in (270,303):draw.ellipse((x,106,x+13,121),fill="#61445e")
            yield name,art
            continue
        if name not in illustrated:
            yield name,plain(name).resize((620,410),Image.Resampling.LANCZOS)
            continue
        # An illustrated inset floats over the road without obscuring the lyrics.
        art=Image.new("RGBA",(620,410));d=ImageDraw.Draw(art)
        d.rounded_rectangle((44,25,610,365),radius=105,fill=(26,17,35,90))
        for box in [(47,316,125,369),(16,358,67,394),(4,395,25,409)]:
            d.ellipse(box,fill="#fae3cb",outline="#624960",width=4)
        d.rounded_rectangle((33,12,600,350),radius=96,fill="#fae3cb",outline="#624960",width=6)
        crop=ImageOps.fit(illustrated[name],(537,308),Image.Resampling.LANCZOS)
        mask=Image.new("L",crop.size)
        ImageDraw.Draw(mask).rounded_rectangle((0,0,536,307),radius=82,fill=255)
        art.paste(crop,(48,27),mask)
        yield name,art


class Adventurer:
    def __init__(self,ctx,root,source,fragment,plain,words):
        self.ctx=ctx
        self.words=words
        self.times=[w["start"] for w in words]
        self.program=ctx.program(vertex_shader=HERO_VS,fragment_shader=fragment)
        p=self.program
        data=np.load(root/"adventurer.npz")
        self.frames=data["motion"]
        self.dance=np.load(root/"dancer.npz")["motion"]
        vbo=ctx.buffer(data["vertices"].tobytes())
        ibo=ctx.buffer(data["triangles"].tobytes())
        self.model=ctx.vertex_array(p,[(vbo,"3f 3f 3f 4f 4f 3f 3f","vp","vn","vc","joint","weight","jaw","lid")],index_buffer=ibo)
        self.matrices=np.repeat(np.eye(4,dtype="f4")[None],96,axis=0)
        bubble=ctx.program(vertex_shader=BUBBLE_VS,fragment_shader=BUBBLE_FS)
        self.overlay=bubble
        self.quad=ctx.vertex_array(bubble,[])
        self.art={}
        for name,image in illustrations(source,plain):
            tex=ctx.texture(image.size,4,image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
            tex.filter=(moderngl.LINEAR,moderngl.LINEAR)
            self.art[name]=tex

    def expressions(self,t):
        i=bisect.bisect_right(self.times,t)-1
        speech=.12
        if i>=0:
            word=self.words[i]
            if word["start"]<=t<word["end"]:
                phase=(t-word["start"])/max(.06,word["end"]-word["start"])
                syllables=re.findall(r"[aeiouy]+|[bcdfghjklmnpqrstvwxz]+",word["word"].lower())
                if syllables:
                    sound=syllables[min(len(syllables)-1,int(phase*len(syllables)))]
                    speech=.24+.55*math.sin(math.pi*phase) if any(a in sound for a in "aeiouy") else .16
        blink=math.exp(-((t%4.29-2.65)/.07)**2)
        return speech,blink

    def draw(self,camera,light,eye,sun,hero,progress,t,dancing=False,heading=None):
        p=self.program
        frames=self.dance if dancing else self.frames
        count=len(frames)
        phase=(progress/(240/92.3 if dancing else 1.11))%1.*count
        i=int(phase)%count
        motion=frames[i]*(1-(phase%1))+frames[(i+1)%count]*(phase%1)
        self.matrices[:len(motion)]=motion
        p["skin"].write(np.ascontiguousarray(self.matrices.transpose((0,2,1))).tobytes())
        # Model faces -Y in Blender; rotate to travel in +X along the road.
        angle=heading if heading is not None else math.pi/2+.083*math.cos(hero[0]*.105)
        c,s=math.cos(angle),math.sin(angle)
        m=np.array(((c,-s,0,hero[0]),(s,c,0,hero[1]),(0,0,1,hero[2]),(0,0,0,1)),dtype="f4")
        if dancing:
            m[:3,:3]@=np.diag((1.06,1.06,.93)).astype("f4")
        p["dancerStyle"].value=float(dancing)
        p["placement"].write(m.T.tobytes())
        p["camera"].write(camera.T.tobytes());p["lightSpace"].write(light.T.tobytes())
        p["eye"].value=tuple(eye);p["sun"].value=tuple(sun)
        p["characterTint"].value=(1,1,1)
        p["shadowMap"].value=0
        p["speech"].value,p["blink"].value=self.expressions(t)
        self.model.render()

    def thought(self,t,camera,hero):
        match=next(((a,b,k) for a,b,k in CUES if a<=t<b),None)
        if match is None:return
        a,b,k=match
        alpha=min(1.,(t-a)/.36,(b-t)/.45)
        alpha=alpha*alpha*(3-2*alpha)
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func=(moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA)
        self.art[k].use(1)
        self.overlay["art"].value=1
        self.overlay["opacity"].value=alpha
        head=camera@np.array((hero[0],hero[1],hero[2]+1.93,1.),dtype="f4")
        x=max(-.62,min(.27,float(head[0]/head[3])+.088))
        self.overlay["rect"].value=(x,.218+.018*math.sin(t*1.5),.608,.716)
        self.quad.render(mode=moderngl.TRIANGLE_STRIP,vertices=4)
        self.ctx.disable(moderngl.BLEND)
        self.ctx.enable(moderngl.DEPTH_TEST)
