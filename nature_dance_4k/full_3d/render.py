"""GPU-style offscreen renderer with shadow maps, atmospheric light, and a flowing river."""
import argparse
import bisect
import json
import math
import os
import re
import subprocess
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image
import sys
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent.parent
NATURE=SOURCE/"nature_dance"
NATURE_3D=NATURE/"full_3d"
sys.path.insert(0,str(NATURE_3D))
import world
from adventurer import Adventurer
from nature_assets import Nature
DURATION=189.949
WIDTH=int(os.environ.get('TOMORROW_WIDTH','1280'))
HEIGHT=int(os.environ.get('TOMORROW_HEIGHT','720'))
RATE=int(os.environ.get('TOMORROW_FPS','12'))
SUN=np.array((-.46,-.48,.75),dtype="f4")
SUN/=np.linalg.norm(SUN)
CUTS=()
# Each transition uses the same world position, including the cutaway holds.
SHOTS=[(0,"est"),(9,"top"),(15,"side"),(23,"mid"),(32,"top"),(38,"pair"),(50,"side"),(54,"mid"),
       (63,"est"),(72,"side"),(78,"top"),(85,"water"),(87,"mid"),(93,"water"),(102,"side"),
       (110,"top"),(118,"est"),(121,"mid"),(132,"side"),(143,"est"),(151,"pair"),(158,"top"),(162,"pair"),
       (170,"mid"),(177,"est"),(184,"summit")]
VIEWS={
    "top":(1.50,-3.65,11.9,.25,.38,54),
    "pair":(4.4,-6.7,2.91,.85,1.12,42),
    "est":(4.9,-9.3,4.4,1.7,1.25,41),
    "side":(2.1,-5.7,2.23,.42,1.15,39),
    "mid":(2.18,-3.15,1.78,.14,1.32,36),
    "water":(4.5,-9.3,4.35,.85,.72,40),
    "summit":(5.1,-10.8,5.65,2.27,1.91,41),
}
VS='''#version 330
in vec3 vp; in vec3 vn; in vec3 vc; in float kind; in float id;
uniform mat4 camera; uniform mat4 lightSpace; uniform mat4 pose[64];
uniform float seconds;
out vec3 position; out vec3 normal; out vec3 color;
out vec4 lightPosition; flat out int surface;
void main(){
   vec4 p=vec4(vp,1); vec3 n=vn;
   if(id>-0.5) {mat4 m=pose[int(id)];p=m*p;n=mat3(m)*n;}
   if(kind>6.5 && kind<7.5){
      p.z += .035*sin(5.4*p.y-3.7*seconds+1.1*p.x)+.016*sin(11.5*p.x+1.6*p.y-5.*seconds);
   } else if(kind>7.5) {
      p.x+=.025*sin(p.x*2.3+p.y*1.9+seconds*2.7);
   }
   position=p.xyz; normal=normalize(n); color=vc; surface=int(kind+.05);
   lightPosition=lightSpace*p; gl_Position=camera*p;
}'''
SHADOW_V='''#version 330
in vec3 vp;
uniform mat4 lightSpace;
void main(){gl_Position=lightSpace*vec4(vp,1);}'''
SHADOW_F='''#version 330
void main(){}'''
FS='''#version 330
in vec3 position; in vec3 normal; in vec3 color;
in vec4 lightPosition; flat in int surface;
out vec4 frag;
uniform sampler2DShadow shadowMap;
uniform vec3 eye;uniform vec3 sun;
uniform vec3 actorAt;uniform float seconds;uniform vec3 characterTint;uniform vec3 vehiclePaint;uniform vec4 movingShadows[4];
float hash(vec2 x){return fract(sin(dot(x,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){
  vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x),u.y);
}
float shadow(vec3 n){
  vec3 p=lightPosition.xyz/lightPosition.w*.5+.5;
  if(any(lessThan(p,vec3(0)))||any(greaterThan(p,vec3(1)))) return 1.;
  float bias=max(.00042,.0013*(1.-dot(n,sun)));
  vec2 e=1./vec2(textureSize(shadowMap,0));
  float sh=0.;
  return texture(shadowMap,vec3(p.xy,p.z-bias));
}
void main(){
  vec3 n=normalize(normal), view=normalize(eye-position);
  if(surface==2||surface==8) n=normalize(n+vec3(0,0,.46));
  vec3 c=color;
  float ni=1.;
  if(surface==1 || surface==3 || surface==6) {
     vec2 tex=position.xy+vec2(position.z*.714,position.z*1.92);
     ni=.74+.33*noise(tex*9.5)+.14*noise(tex*41.);
     if(surface==6 && abs(n.z)>.37 && position.z>2.5){
       float tiles=fract(tex.x*6.4+floor(tex.y*7.0)*.51);
       ni*=.76+.28*smoothstep(0.,.18,tiles);
     }
  }
  if(surface==2) ni=.83+.28*noise(position.xy*23.+position.z*1.67);
  if(surface==4) c*=characterTint;
  if(surface==9) c=vehiclePaint;
  c*=ni;
  if(surface==7){
     vec2 q=position.xy;
     float k=seconds;
     float a=6.4*q.y-4.8*k+2.85*sin(1.48*q.x+.6*k)+4.4*noise(q*.73);
     float b=11.2*q.x+3.2*q.y-5.6*k;
     n=normalize(vec3(.14*cos(b)+.06*sin(a*.93),.22*cos(a)+.07*sin(b),1.));
     float f=pow(1.-max(0.,dot(view,n)),4.);
     float glint=pow(max(0.,dot(reflect(-sun,n),view)),76.);
     float r=noise(vec2(q.x*17.,(q.y-k*.95)*4.9));
     float foam=smoothstep(.87,.955,r)*smoothstep(.19,.93,abs(sin(q.y*3.9-q.x*4.3-k*3.5)));
     vec3 deep=vec3(.012,.113,.125), sky=vec3(.35,.57,.66);
     c=mix(deep+vec3(.038,.082,.057)*noise(q*1.82),sky,.09+.75*f);
     c+=glint*vec3(.77,.63,.42)*.65+foam*.27;
     c*=.71+.29*shadow(n);
  } else {
     float ndl=max(0.,dot(n,sun));
     float sh=shadow(n);
     float rim=pow(1.-max(0.,dot(n,view)),2.);
     float ambient=.45+.25*max(0.,n.z);
     float gloss=pow(max(0.,dot(normalize(view+sun),n)),surface==9?116.:(surface==4?35.:44.));
     vec3 key=vec3(1.20,1.01,.76);
     c=c*(vec3(.77,.86,1.03)*ambient+key*ndl*sh*.88);
     c+=gloss*(surface==5?.15:.037)*sh+rim*vec3(.068,.069,.083);
     if(surface==5)c+=vec3(.11,.053,.015);
     if(surface==9||surface==10){
         vec3 ref=reflect(-view,n);
         float coat=pow(1.-max(0.,dot(view,n)),3.);
         c+=mix(vec3(.16,.14,.11),vec3(.46,.65,.83),max(0.,ref.z))*(surface==10?.38:.23)*(.30+.70*coat);
         c+=gloss*.85*key*sh;
     }
     if(surface!=4) {
        vec2 off=position.xy-actorAt.xy;
        float contact=exp(-13.*(off.x*off.x+2.5*off.y*off.y))*smoothstep(.20,0.,abs(position.z-actorAt.z));
        float castShadow=exp(-3.9*dot(off-vec2(.45,.50),off-vec2(.45,.50)))*smoothstep(.22,0.,abs(position.z-actorAt.z));
        c*=1.-.28*contact-.17*castShadow;
        for(int i=0;i<4;i++){
            vec4 a=movingShadows[i];vec2 d=position.xy-a.xy;
            float fade=1.-smoothstep(.025,.20,abs(position.z-a.z));
            float d2=dot(d,d)*a.w;
            if(fade>0.&&d2<6.)c*=1.-.24*fade*exp(-d2);
        }
     }
  }
  float haze=1.-exp(-max(length(eye-position)-12.,0.)*.0055);
  vec3 hazeColor=vec3(.52,.63,.71)+vec3(.063,.028,0.)*max(0.,dot(sun,normalize(position-eye)));
  c=mix(c,hazeColor,haze*.87);
  c=c/(.74+c*.66);
  frag=vec4(pow(clamp(c,0.,1.),vec3(.49)),1.);
}'''
SKY_V='''#version 330
out vec2 uv;
void main(){vec2 pts[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));uv=pts[gl_VertexID]*.5+.5;gl_Position=vec4(pts[gl_VertexID],.999,1);}'''
SKY_F='''#version 330
in vec2 uv;out vec4 frag;uniform mat4 inverseCamera;uniform vec3 eye;uniform vec3 sun;
float h(vec2 p){return fract(sin(dot(p,vec2(41.73,169.45)))*47149.26);}
float n(vec2 p){vec2 i=floor(p), f=fract(p);vec2 u=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),u.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),u.x),u.y);}
float fb(vec2 p){return .54*n(p)+.27*n(p*2.04)+.13*n(p*4.11)+.06*n(p*8.2);}
void main(){vec4 p=inverseCamera*vec4(uv*2.-1.,1,1);vec3 ray=normalize(p.xyz/p.w-eye);
 float t=clamp(ray.z*3.1+.06,0.,1.);float s=pow(max(0.,dot(ray,sun)),15.);
 vec3 c=mix(vec3(.90,.77,.70),vec3(.43,.66,.88),t)+s*vec3(.2,.135,.04);
 vec2 q=ray.xy/max(.095,ray.z+.14);
 float cloud=smoothstep(.54,.74,fb(q*2.2+vec2(2.46,6.7)))*smoothstep(.025,.13,ray.z);
 c=mix(c,vec3(.98,.89,.82),cloud*.71);frag=vec4(c,1);
}'''

def view(eye,target):
    eye,target=np.asarray(eye),np.asarray(target)
    f=target-eye;f=f/np.linalg.norm(f)
    r=np.cross(f,(0,0,1));r=r/np.linalg.norm(r)
    u=np.cross(r,f)
    m=np.eye(4,dtype="f4")
    m[:3,:3]=(r,u,-f)
    m[:3,3]=-m[:3,:3]@eye
    return m

def persp(deg):
    n,f=.10,280.
    a=1/math.tan(math.radians(deg)*.5)
    m=np.zeros((4,4),dtype="f4")
    m[0,0]=a*HEIGHT/WIDTH;m[1,1]=a;m[2,2]=(f+n)/(n-f);m[2,3]=2*f*n/(n-f);m[3,2]=-1
    return m

def ortho(l,r,b,t,n,f):
    return np.array([[2/(r-l),0,0,-(r+l)/(r-l)],[0,2/(t-b),0,-(t+b)/(t-b)],
                     [0,0,-2/(f-n),-(f+n)/(f-n)],[0,0,0,1]],dtype="f4")

def mbytes(m):return np.ascontiguousarray(m.T,dtype="f4").tobytes()

def start_pos(t):
    held=sum(max(0,min(t,b)-a) for a,b,_ in CUTS if t>a)
    hold=sum(max(0,min(t,b)-a) for a,b in ((57.1,57.95),(157.7,158.8)) if t>a)
    progress=max(0,t-held-hold)
    end=DURATION-3.5-sum(b-a for a,b,_ in CUTS)-1.95
    if progress>end:progress=end+1.7*world.smooth((progress-end)/2.7)
    return -65.7+.85*progress,progress

def location(t):
    x,p=start_pos(t)
    return np.array((x,world.route_y(x),world.climb(x)+(.043 if abs(x)<5.05 else .025)),dtype="f4"),p

def camera(t,hero):
    mark,label=SHOTS[bisect.bisect_right(SHOTS,(t,"zz"))-1]
    dx,dy,dz,tx,tz,fov=VIEWS[label]
    q=min(1,(t-mark)/8)
    if label=="water":
        dx=4.8+1.1*q
        tx=1.4
    if label=="summit":
        dx=3.5-2.0*q;dy=-9.2-.8*q;dz=2.54+.40*q;tx=1.6;tz=2.88;fov=51
    eye=hero+np.array((dx+.28*math.sin(t*.32),dy-.33*math.sin(q*2),dz))
    target=hero+np.array((tx,-.90 if label=="top" else .17,tz))
    return eye.astype("f4"),persp(fov)@view(eye,target)

def cutaways():
    with Image.open(SOURCE/"mountain_journey"/"imagined.png") as image:
        x,y=image.width//2,image.height//2
        out=[]
        for b in [(0,0,x-2,y-2),(x+2,0,image.width,y-2),(0,y+2,x-2,image.height),(x+2,y+2,image.width,image.height)]:
            out.append(image.crop(b).convert("RGB").resize((WIDTH+100,HEIGHT+60),Image.Resampling.LANCZOS))
        return out

class Renderer:
    def __init__(self):
        ctx=moderngl.create_standalone_context(require=330,backend="egl")
        self.ctx=ctx
        self.fbo=ctx.simple_framebuffer((WIDTH,HEIGHT),components=3)
        self.shader=ctx.program(vertex_shader=VS,fragment_shader=FS)
        self.sky=ctx.program(vertex_shader=SKY_V,fragment_shader=SKY_F)
        self.skyvao=ctx.vertex_array(self.sky,[])
        glscene=ROOT/"world.npz"
        if not glscene.is_file():
            terrain,water,needles=world.make_world()
            np.savez(glscene,terrain=terrain,water=water,needles=needles)
        archive=np.load(glscene)
        terrain,water=archive["terrain"],archive["water"]
        data=np.load(NATURE_3D/"singer.npz")
        self.actor_data=data["motion"]
        self.names=list(data["names"])
        self.lip=self.names.index("Singer • singing mouth")
        self.poses=np.repeat(np.eye(4,dtype="f4")[None],64,axis=0)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.depth=ctx.depth_texture((4096,3072))
        self.depth.compare_func="<="
        self.depth.repeat_x=False;self.depth.repeat_y=False
        shadow_fbo=ctx.framebuffer(depth_attachment=self.depth)
        self.light=ortho(-117,117,-84,84,1,330)@view(SUN*153+np.array((6,24,3)),(6,24,3))
        dp=ctx.program(vertex_shader=SHADOW_V,fragment_shader=SHADOW_F)
        dp["lightSpace"].write(mbytes(self.light))
        shadow_mesh=ctx.buffer(np.ascontiguousarray(terrain[:,:3]).tobytes())
        shadow_vao=ctx.vertex_array(dp,[(shadow_mesh,"3f","vp")])
        shadow_fbo.use();shadow_fbo.clear(depth=1.);shadow_vao.render()
        shadow_fbo.release();shadow_vao.release();shadow_mesh.release()
        self.mesh=self.vao(terrain);self.water=self.vao(water);self.singer=self.vao(data["geometry"])
        extras=world.Mesh()
        extras.box(0,0,.29,.67,.47,.42,(.52,.34,.13),4)
        extras.box(0,0,.56,.47,.32,.18,(.22,.48,.51),4)
        for xx in (-.22,.22):
            for yy in (-.24,.24):
                extras.oval(xx,yy,.151,.135,.041,.135,(.095,.071,.067),4,n=8,m=4)
        for yy in (-.085,.085):
            extras.oval(.242,yy,.568,.021,.035,.029,(.78,.86,.46),5,n=6,m=3)
        self.robot=self.dynamic(extras)
        drone=world.Mesh()
        drone.oval(0,0,0,.22,.18,.081,(.215,.49,.54),4,n=12,m=5)
        for xx in (-.32,.32):
            for yy in (-.30,.30):
                drone.tube((0.,0.,0.),(xx,yy,0.02),.026,.015,(.14,.22,.30))
                drone.oval(xx,yy,.024,.154,.151,.025,(.28,.35,.40),4,n=9,m=4)
        drone.oval(.16,0,-.048,.110,.065,.045,(.42,.55,.57),5,n=8,m=4)
        self.drone=self.dynamic(drone)
        self.birds=[]
        for i in range(16):
            v=world.Mesh();phase=i*math.tau/16
            v.oval(0,0,0,.18,.046,.044,(.115,.098,.093),2,n=9,m=4)
            v.oval(.137,0,.020,.073,.041,.044,(.15,.13,.11),2,n=7,m=4)
            for side in (-1,1):
                el=.13*math.sin(phase);tip=.24*math.sin(phase-.40)
                a=(.08,0,.005);b=(.01,.17*side,el);c=(-.075,.35*side,tip);d=(-.18,.27*side,tip*.83)
                v.quad(a,b,c,d,(.12,.105,.095),2)
                v.tri(c,(-.086,.409*side,tip-.025),d,(.085,.080,.070),2)
            self.birds.append(self.dynamic(v))
        phone=world.Mesh()
        phone.box(0,0,0,.033,.106,.169,(.10,.18,.22),4)
        phone.box(.018,-.003,0,.01,.084,.139,(.15,.57,.66),5)
        self.phone=self.dynamic(phone)
        self.nature=Nature(self,archive["needles"],NATURE/"assets")
        self.stills=cutaways()
        self.words=[w for line in json.loads((SOURCE/"street_walk"/"vocals.json").read_text()) for w in line["words"]]
        self.starts=[w["start"] for w in self.words]
        sys.path.insert(0,str(SOURCE/"street_walk"))
        from render_street import bubble_art
        self.adventurer=Adventurer(ctx,NATURE_3D,SOURCE,FS,bubble_art,self.words)

    def vao(self,arr):
        v=self.ctx.buffer(arr.tobytes())
        return self.ctx.vertex_array(self.shader,[(v,"3f 3f 3f 1f 1f","vp","vn","vc","kind","id")])
    def dynamic(self,mesh):
        a=mesh.array();a[:,-1]=0
        return self.vao(a)
    def pose(self,matrices):
        self.poses[:len(matrices)]=matrices
        self.shader["pose"].write(np.ascontiguousarray(self.poses.transpose((0,2,1))).tobytes())
    def motion(self,at,progress,t,heading=1,scale=1,tint=(1,1,1),singing=False):
        frame=round((progress%1.10)*24)%26
        p=self.actor_data[26+frame].copy()
        if singing:
            idx=bisect.bisect_right(self.starts,t)-1
            factor=.63
            if idx>=0:
                w=self.words[idx]
                if w["start"]<=t<=w["end"]:
                    q=(t-w["start"])/max(.08,w["end"]-w["start"])
                    vowels=re.findall("[aeiouy]+|[bcdfghjklmnpqrstvwxz]+",w["word"].lower())
                    if vowels:
                        g=vowels[min(len(vowels)-1,int(q*len(vowels)))]
                        factor=(1.12+1.31*math.sin(math.pi*q)) if any(a in g for a in "aeiouy") else .83
            p[self.lip,:3,2]*=factor
        placed=np.eye(4,dtype="f4")
        placed[0,0]=scale*heading;placed[1,1]=scale*heading;placed[2,2]=scale;placed[:3,3]=at
        self.pose(placed@p)
        self.shader["characterTint"].value=tint
        self.singer.render()
    def static_actor(self,vao,pos,heading=0):
        m=np.eye(4,dtype="f4");m[0,0]=m[1,1]=math.cos(heading)
        m[1,0]=math.sin(heading);m[0,1]=-m[1,0];m[:3,3]=pos
        self.pose(m[None]);vao.render()
    def frame(self,t):
        for a,b,i in CUTS:
            if a<=t<b:
                img=self.stills[i]
                q=(t-a)/(b-a)
                return img.crop((round(7+q*72),round(8+q*35),round(7+q*72)+WIDTH,round(8+q*35)+HEIGHT)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        hero,progress=location(t)
        eye,cam=camera(t,hero)
        self.fbo.use();self.fbo.clear(.58,.68,.77,1.,depth=1.)
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.sky["inverseCamera"].write(mbytes(np.linalg.inv(cam)))
        self.sky["eye"].value=tuple(eye);self.sky["sun"].value=tuple(SUN)
        self.skyvao.render(vertices=3)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.depth.use(0)
        s=self.shader
        s["shadowMap"].value=0
        s["camera"].write(mbytes(cam));s["lightSpace"].write(mbytes(self.light))
        s["seconds"].value=t
        s["sun"].value=tuple(SUN);s["eye"].value=tuple(eye)
        s["actorAt"].value=tuple(hero);s["characterTint"].value=(1,1,1)
        shadows=np.asarray([(900,900,0.,1.)]*4,dtype="f4")
        if 3<t<43:
            x=-81+1.43*(t-3);shadows[0]=(x,world.route_y(x)-4.8,world.climb(x),1.1)
        if 21<t<57:
            x=-25-1.15*(t-21);shadows[1]=(x,world.route_y(x)-3.02,world.climb(x),1.1)
        if 84<t<102:
            x=4.5+.69*(t-84);y=2.4+.47*math.sin(t*.41)
            shadows[2]=(x,y,world.terrain(x,y),6.5)
        if 113<t<134:
            x=21.+1.32*(t-113);y=2.31+.72*math.sin(t*.45)
            shadows[2]=(x,y,world.terrain(x,y),6.5)
        for start,end,x0,y_lane in ((32,52,-36.5,1.12),(151,168,64.7,1.66)):
            if start<=t<end:
                x=x0+.51*(t-start)
                shadows[3]=(x,world.route_y(x)+y_lane,world.climb(x),11.)
        s["movingShadows"].write(shadows.tobytes())
        self.mesh.render();self.water.render()
        self.nature.leaves(cam,eye,t)
        if 3<t<43:
            x=-81+1.43*(t-3)
            if abs(x-hero[0])<22:
                self.nature.vehicle(x,world.route_y(x)-5.02,world.climb(x)+.015,math.pi/2,t-3,1.43,(.47,.040,.032))
        if 21<t<57:
            x=-25-1.15*(t-21)
            if abs(x-hero[0])<22:
                self.nature.vehicle(x,world.route_y(x)-3.02,world.climb(x)+.015,-math.pi/2,t-21,1.15,(.040,.243,.288))
        if 84<t<102:
            x=4.5+.69*(t-84);y=2.4+.47*math.sin(t*.41)
            if abs(x-hero[0])<15:
                self.nature.fox(0,(t-84)*1.33,x,y,world.terrain(x,y)+.024,math.pi/2)
        if 113<t<134:
            x=21.+1.32*(t-113);y=2.31+.72*math.sin(t*.45)
            if abs(x-hero[0])<14:
                self.nature.fox(1,(t-113)*1.54,x,y,world.terrain(x,y)+.028,math.pi/2)
        # Other road users occupy distinct lanes. The delivery robot yields at the market crossing.
        if 27<t<63:
            for i in range(3):
                cx=-43+8*i+(.24 if i%2==0 else -.36)*(t-32)
                if abs(hero[0]-cx)<15:
                    yy=world.route_y(cx)+(.93 if i%2 else 1.49)
                    self.motion((cx,yy,world.climb(cx)+.04),t*.39+i*.35,t,
                                heading=-1 if i%2 else 1,scale=.93+i*.04,
                                tint=((1.19,.72,.90),(.77,.83,1.32),(1.05,1.19,.65))[i])
                    if i==0:
                        self.static_actor(self.phone,(cx+.29,yy-.18,world.climb(cx)+1.22),-.37)
            cx=location(57.3)[0][0]+1.2+.36*max(0,t-58.)
            self.static_actor(self.robot,(cx,world.route_y(cx)-.78,world.climb(cx)+.03))
        if 75<t<101:
            y=2.5+2.6*math.sin(t*.52)
            self.static_actor(self.drone,(world.river_center(y)+.8*math.sin(t*.76),y,1.38+.23*math.cos(t*1.1)),t*.47)
            cx=-2.19
            if abs(hero[0]-cx)<14:
                self.motion((cx,1.06,world.climb(cx)+.05),.39,t,scale=.91,tint=(1.26,1.13,.78))
        if 149<t<174:
            cx=location(158.7)[0][0]+1.5+max(0,t-161.3)*.60
            if abs(hero[0]-cx)<14:
                self.motion((cx,world.route_y(cx)+1.0,world.climb(cx)+.025),max(0,t-160.4)*.68,t,heading=-1 if t<161.3 else 1,scale=.9,tint=(1.29,.83,1.14))
        for a,b,x0,y0,z0 in [(76.,89.,-12,5.5,4.3),(172.,186.,76,10.0,14.7)]:
            if a<t<b:
                dt=t-a
                for i in range(5):
                    x=x0+1.89*dt+i*.67
                    y=y0+.25*dt+i*.55
                    z=z0+.095*dt+.24*math.sin(t*.71+i*.9)
                    self.static_actor(self.birds[int(t*33+i*3)%16],(x,y,z),.28)
        for start,end,x0,y_lane in ((32,52,-36.5,1.12),(151,168,64.7,1.66)):
            if start<=t<end:
                distance=(t-start)*.51
                x=x0+distance
                y=world.route_y(x)+y_lane
                if abs(x-hero[0])<13:
                    pos=(x,y,world.climb(x)+.025)
                    self.adventurer.draw(cam,self.light,eye,SUN,pos,t-.19,t,dancing=True,heading=.25+.34*math.sin(t*1.20))
        self.adventurer.draw(cam,self.light,eye,SUN,hero,progress,t)
        self.adventurer.thought(t,cam,hero)
        return self.fbo.read(components=3,alignment=1)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--still",type=float)
    p.add_argument("--start",type=int,default=0)
    p.add_argument("--end",type=int,default=math.ceil(DURATION*RATE))
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    r=Renderer()
    if a.still is not None:
        Image.frombytes("RGB",(WIDTH,HEIGHT),r.frame(a.still)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(a.out)
        return
    filters=(f"vflip,settb=1/{RATE},setpts=N+{a.start},fps=24,"
             "fade=t=in:st=0:d=0.45,fade=t=out:st=187.6:d=2.3,"
             f"ass={SOURCE/'street_walk'/'lyrics.ass'},setpts=PTS-STARTPTS,"
             "scale=out_color_matrix=bt709,setsar=1")
    output_frames=2*(a.end-a.start)-(1 if a.end==math.ceil(DURATION*RATE) else 0)
    c=["ffmpeg","-nostdin","-y","-v","error","-filter_threads","1","-f","rawvideo","-pix_fmt","rgb24",
       "-video_size",f"{WIDTH}x{HEIGHT}","-framerate",str(RATE),"-i","pipe:0","-vf",filters,
       "-frames:v",str(output_frames),"-r","24","-fps_mode","cfr","-c:v","libx264","-threads","2",
       "-preset","veryfast","-crf","18","-maxrate","38M","-bufsize","76M",
       "-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
       "-movflags","+faststart",str(a.out)]
    with subprocess.Popen(c,stdin=subprocess.PIPE) as proc:
        for index in range(a.start,a.end):
            proc.stdin.write(r.frame(index/RATE))
            if (index-a.start)%(RATE*10)==0:
                print("Rendered",index/RATE,flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__=="__main__":
    main()
