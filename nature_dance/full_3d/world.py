"""Geometry for the village-to-mountain music-video route."""
import math
import random
import numpy as np

rng=random.Random(791)
TAU=math.tau
SPRIGS=[]
COLLIDERS=[]

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)

def climb(x):
    return .19*smooth((x+26)/21)+.19*smooth((5-x)/8)+9.3*smooth((x-19)/82)

def route_y(x):
    return .82*math.sin(x*.105)*smooth((abs(x)-7)/19)+1.2*smooth((x-48)/25)

def river_center(y):
    return 1.68*math.sin(y*.123)+.92*math.sin(y*.066)

def terrain(x,y):
    base=climb(x)-.14
    d=abs(y-route_y(x))
    uneven=(.28*math.sin(x*.43+y*.47)+.24*math.sin(x*.23-y*.59)+.13*math.cos(y*1.34+x*.56))*smooth((d-1.25)/4.8)
    if -85<x<-17:
        uneven*=smooth((abs(y-(route_y(x)-4.02))-2.1)/.95)
    hill=0
    for mx,my,z,sx,sy in [(-82,28,12,17,12),(-51,42,19,21,18),(-18,40,16,15,14),(20,32,18,16,14),(44,49,27,18,17),(79,40,23,15,14),(108,57,46,14,16),(126,80,54,22,20),(29,76,33,23,18),(-72,81,38,22,18)]:
        dx=(x-mx)/sx;dy=(y-my)/sy
        hill+=z*math.exp(-((dx*dx+dy*dy)**.86))*(1+.10*math.sin(x*.35+y*.17)+.047*math.cos(x*.81-y*.46))
    hill*=smooth((y-3)/15)
    cut=smooth((4.9-abs(x-river_center(y)))/2.2)
    bed=-1.21+.07*math.sin(y)
    return (base+uneven+hill)*(1-cut)+bed*cut

class Mesh:
    def __init__(self):self.data=[]
    def tri(self,a,b,c,color,kind=0,normal=None,ns=None):
        if ns is None:
            if normal is None:
                ax,ay,az=(b[j]-a[j] for j in range(3))
                bx,by,bz=(c[j]-a[j] for j in range(3))
                normal=(ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx)
                length=math.sqrt(sum(v*v for v in normal)) or 1
                normal=tuple(v/length for v in normal)
            ns=(normal,)*3
        self.data.extend((*p,*n,*color,kind,-1.) for p,n in zip((a,b,c),ns))
    def quad(self,a,b,c,d,col,k=0,n=None):
        self.tri(a,b,c,col,k,n);self.tri(a,c,d,col,k,n)
    def box(self,x,y,z,dx,dy,dz,c,kind=0):
        a,b=x-dx/2,x+dx/2;l,r=y-dy/2,y+dy/2;lo,hi=z-dz/2,z+dz/2
        self.quad((a,l,hi),(b,l,hi),(b,r,hi),(a,r,hi),c,kind,(0,0,1))
        self.quad((a,l,lo),(b,l,lo),(b,l,hi),(a,l,hi),c,kind,(0,-1,0))
        self.quad((b,l,lo),(b,r,lo),(b,r,hi),(b,l,hi),c,kind,(1,0,0))
        self.quad((b,r,lo),(a,r,lo),(a,r,hi),(b,r,hi),c,kind,(0,1,0))
        self.quad((a,r,lo),(a,l,lo),(a,l,hi),(a,r,hi),c,kind,(-1,0,0))
    def oval(self,x,y,z,rx,ry,rz,c,k=0,n=9,m=5):
        def pt(i,j):
            a=i*TAU/n; b=math.pi*(j/m-.5)
            normal=(math.cos(b)*math.cos(a),math.cos(b)*math.sin(a),math.sin(b))
            return (x+rx*normal[0],y+ry*normal[1],z+rz*normal[2]),normal
        for i in range(n):
            for j in range(m):
                a,an=pt(i,j);b,bn=pt(i+1,j);c1,cn=pt(i+1,j+1);d,dn=pt(i,j+1)
                self.tri(a,b,c1,c,k,ns=(an,bn,cn))
                self.tri(a,c1,d,c,k,ns=(an,cn,dn))
    def tube(self,a,b,r0,r1,col,k=0,n=8):
        axis=np.array(b)-a; axis/=np.linalg.norm(axis)
        seed=np.array((0.,0.,1.)) if abs(axis[2])<.9 else np.array((1.,0.,0.))
        u=np.cross(axis,seed);u/=np.linalg.norm(u);v=np.cross(axis,u)
        def pt(center,r,i):
            a=i*TAU/n
            return tuple(np.array(center)+r*(u*math.cos(a)+v*math.sin(a)))
        for i in range(n):
            self.quad(pt(a,r0,i),pt(a,r0,i+1),pt(b,r1,i+1),pt(b,r1,i),col,k)
    def array(self):return np.asarray(self.data,dtype="f4")

def house(mesh,x,y,w,d,h,col,roof,shop=False):
    z=terrain(x,y)
    front=y-d/2
    COLLIDERS.append(("building",x,y,z+h/2,w,d,h))
    mesh.box(x,y,z+h*.5,w,d,h,col,1)
    mesh.box(x,y,z+.22,w+.12,d+.13,.44,(.30,.24,.16),1)
    far=front+d
    g=h*.31
    a=(x-w*.55,front-.24,z+h);b=(x+w*.55,front-.24,z+h)
    c=(x+w*.55,far+.22,z+h);e=(x-w*.55,far+.22,z+h)
    f=(x-w*.55,y,z+h+g);j=(x+w*.55,y,z+h+g)
    mesh.quad(a,b,j,f,roof,6)
    mesh.quad(f,j,c,e,roof,6)
    mesh.tri(a,f,e,col,1);mesh.tri(b,c,j,col,1)
    beam=(.19,.12,.065)
    trim=(.58,.48,.32)
    glass=(.37,.48,.42)
    for i in (-1,1):
        xf=x+i*w*.30
        for yf in (front+.03,far-.03):
            mesh.box(xf,yf,z+h+g*.08,.36,.35,.74,beam,1)
            mesh.box(xf,yf,z+h+g*.08+.41,.47,.45,.11,trim,1)
    mesh.box(x,front-.07,z+.80,.83,.13,1.6,beam,6)
    mesh.box(x+.28,front-.154,z+.87,.079,.05,.075,(.84,.62,.25),5)
    for row in range(1 if h<3.3 else 2):
        top=z+1.33+row*1.62
        for side in (-1,1):
            xx=x+side*w*.30
            mesh.box(xx,front-.018,top,.94,.16,1.05,trim,1)
            mesh.box(xx,front-.11,top,.70,.10,.83,glass,5)
            mesh.box(xx,front-.173,top,.052,.05,.84,beam,0)
            mesh.box(xx,front-.173,top,.72,.05,.048,beam,0)
            for k in (-1,1):
                mesh.box(xx+k*.49,front-.074,top,.23,.16,.91,(.18,.35,.315),6)
            mesh.box(xx,front-.18,top-.53,1.04,.33,.09,trim,1)
    for side in (-1,1):
        xx=x+side*w*.44
        mesh.box(xx,front-.045,z+h/2,.095,.11,h,trim,1)
    if shop:
        y0=front-.08;y1=front-1.35
        for n in range(12):
            l=x-w*.44+n*(w*.88/12);r=l+w*.88/12
            c=(.70,.30,.156) if n%2 else (.77,.64,.38)
            mesh.quad((l,y1,z+1.9),(r,y1,z+1.9),(r,y0,z+2.32),(l,y0,z+2.32),c)
            mesh.quad((l,y1,z+1.76),(r,y1,z+1.76),(r,y1,z+1.9),(l,y1,z+1.9),c)
        mesh.box(x,front-.76,z+.52,w*.85,.80,1.,beam,6)
        COLLIDERS.append(("market stall",x,front-.76,z+.56,w*.87,.86,1.12))
        for k in range(32):
            xx=x+rng.uniform(-w*.39,w*.39)
            yy=front-rng.uniform(.45,1.06)
            c=rng.choice(((.7,.18,.063),(.67,.38,.078),(.36,.47,.074)))
            mesh.oval(xx,yy,z+1.05,.125,.103,.102,c,n=5,m=3)

def tree(mesh,x,y,h,pine):
    z=terrain(x,y)
    lean=rng.uniform(-.16,.16)*h
    r=.114*h+abs(lean)*.20
    COLLIDERS.append(("tree trunk",x,y,z+1.3,r,r,2.8))
    top=(x+lean,y,z+h)
    trunk=(.19,.106,.060)
    mesh.tube((x,y,z-.09),top,h*.043,h*.007,trunk,6,6)
    if pine:
        for layer in range(8):
            age=layer/8
            height=z+h*(.25+.68*age)
            radius=h*(.28-.23*age)
            for i in range(7):
                a=TAU*i/7+layer*.64
                rr=radius*rng.uniform(.78,1.12)
                cx=x+lean*age
                sx,sy=math.cos(a),math.sin(a)
                start=(cx,y,height)
                end=(cx+sx*rr,y+sy*rr,height+h*.078)
                mesh.tube(start,end,.024*(1-age)+.006,.002,trunk,6,5)
                for k in range(4):
                    f=(k+.9)/4.3
                    bx,by,bz=cx+sx*rr*f,y+sy*rr*f,height+.077*h*f
                    for side in (-1,1):
                        ang=a+side*(.68+.13*math.sin(k))
                        tx,ty=math.cos(ang),math.sin(ang)
                        zz=.16+h*(.064-.02*age)
                        spread=.18+h*(.073-.03*age)
                        w=spread*.27
                        width=(-ty*w,tx*w,.08*w)
                        wind=min(.12,rr*.11)
                        cards=[(bx-width[0],by-width[1],bz,0,0),
                               (bx+width[0],by+width[1],bz+width[2],1,0),
                               (bx+tx*spread+width[0],by+ty*spread+width[1],bz+zz,1,1),
                               (bx+tx*spread-width[0],by+ty*spread-width[1],bz+zz-width[2],0,1)]
                        tint=.76+.22*rng.random()+.16*age
                        for j in (0,1,2,0,2,3):
                            xx,yy,zz2,u,v=cards[j]
                            SPRIGS.append((xx,yy,zz2,u,v,wind*v,tint))
    else:
        for i in range(11):
            a=i*2.4
            r=h*rng.uniform(.09,.31)
            loc=(x+lean*.7+r*math.cos(a),y+r*math.sin(a),z+h*rng.uniform(.61,.94))
            if i%3==0:mesh.tube((x,y,z+h*.36),loc,h*.016,h*.005,trunk,6,5)
            size=h*rng.uniform(.135,.23)
            c=rng.choice(((.14,.272,.071),(.208,.35,.081),(.097,.208,.076),(.248,.35,.098)))
            mesh.oval(*loc,size,size*.9,size*.83,c,2,n=8,m=4)

def make_world():
    rng.seed(791);SPRIGS.clear();COLLIDERS.clear()
    mesh=Mesh()
    nx,ny=183,110
    xs=np.linspace(-110,125,nx)
    ys=np.linspace(-28,105,ny)
    points=[[(float(x),float(y),terrain(x,y)) for x in xs] for y in ys]
    def normal(j,i):
        p=points[j][i];a=points[j][min(nx-1,i+1)];b=points[min(ny-1,j+1)][i]
        return ((p[2]-a[2])*.76,(p[2]-b[2])*.76,1)
    for j in range(ny-1):
        for i in range(nx-1):
            a,b,c,d=points[j][i],points[j][i+1],points[j+1][i+1],points[j+1][i]
            avg=(a[2]+c[2])*.5
            z=smooth((avg-9)/18)
            if j>72: z=max(z,.48)
            color=(.162+z*.18,.229+z*.08,.083+z*.171)
            ns=[normal(j,i),normal(j,i+1),normal(j+1,i+1),normal(j+1,i)]
            mesh.tri(a,b,c,color,1,ns=ns[:3]);mesh.tri(a,c,d,color,1,ns=[ns[i] for i in (0,2,3)])
    # The same road connects all five camera segments.
    for i in range(390):
        x=-88+i*.5
        if abs(x)<5:continue
        z=climb(x)+.022
        zz=climb(x+.5)+.022
        y=route_y(x);yy=route_y(x+.5)
        w=1.92 if x<-21 else 1.25
        mesh.quad((x,y-w,z),(x+.5,yy-w,zz),(x+.5,yy+w,zz),(x,y+w,z),(.42,.275,.147) if x>-21 else (.405,.318,.218),3)
        if x<-24:
            for k in range(4):
                offset=k*.96-1.46
                mesh.box(x+.246,y+offset,z+.010,.46,.925,.025,(.35+rng.random()*.12,.28,.205),1)
    # A separate motor lane runs beside the pedestrian paving.
    for i in range(133):
        x=-84+i*.5
        y=route_y(x)-4.02
        yy=route_y(x+.5)-4.02
        w=1.97
        z=climb(x)-.015
        zr=climb(x+.5)-.015
        mesh.quad((x,y-w,z),(x+.5,yy-w,zr),(x+.5,yy+w,zr),(x,y+w,z),(.193,.188,.176),3)
        if i%8<4:
            mesh.box(x+.23,y,z+.008,.445,.048,.014,(.68,.52,.29))
    # Stone bridge with timber rail and inset masonry facing.
    deck=climb(0)+.03
    for i in range(22):
        x=-5.+(.5+i)*10/22
        for j in range(5):
            mesh.box(x,(j-2)*.53,deck-.052,.433,.512,.105,(.37+rng.random()*.14,.326,.244),1)
        for side in (-1,1):
            z0=-.89+1.18*max(0,1-(x/4.67)**2)**.5
            mesh.box(x,side*1.37,(deck+z0)/2,.451,.23,max(.13,deck-z0),(.32,.29,.23),1)
    for side in (-1,1):
        yy=side*1.42
        COLLIDERS.append(("bridge rail",0.,yy,deck+.35,9.8,.18,.78))
        for x in (-4.73,-3.2,-1.62,0,1.62,3.2,4.73):
            mesh.box(x,yy,deck+.31,.14,.13,.64,(.25,.142,.078),6)
        for z in (.28,.58):
            mesh.box(0,yy,deck+z,9.6,.10,.11,(.32,.182,.086),6)
    pal=[(.65,.44,.27),(.69,.57,.39),(.48,.44,.32),(.55,.32,.26),(.67,.54,.39)]
    for i,x in enumerate(np.arange(-84.,-25.,5.65)):
        y=rng.uniform(4.6,6.7)
        house(mesh,float(x),y,rng.uniform(4.36,5.65),rng.uniform(3.2,4.83),rng.uniform(2.78,4.96),pal[i%5],(.397,.153,.079),shop=x>-60)
        if i%2==0:
            house(mesh,float(x-1.7),y+7.,4.7,3.8,3.0,pal[(i+2)%5],(.28,.136,.090))
    for i in range(335):
        x=rng.uniform(-103,119);y=rng.uniform(-15,73)
        if abs(x-river_center(y))<4.9 or y<route_y(x)+2.7 or (-89<x<-22 and 0<y<13):
            continue
        h=rng.uniform(2.3,6.9)*(1 if y<23 else 1.3)
        tree(mesh,x,y,h,pine=x>-17 or y>20)
    for i in range(440):
        x=rng.uniform(-94,112);y=rng.uniform(-16,19)
        if abs(y-route_y(x))<1.8 or (-84<x<-17 and -6.40<y-route_y(x)<8):
            continue
        z=terrain(x,y)
        d=rng.uniform(.07,.70)
        ry=d*rng.uniform(.7,1.4)
        mesh.oval(x,y,z+.09,d,ry,d*.58,(.27,.256,.216),1,n=6,m=3)
        COLLIDERS.append(("riverbank rock",x,y,z+.09,2*d,2*ry,1.16*d))
    for x,lane,rx in ((39.15,0.,.48),):
        y=route_y(x)+lane;z=climb(x)+.22
        mesh.oval(x,y,z,rx,.45,.39,(.28,.253,.215),1,n=12,m=8)
        COLLIDERS.append(("trail boulder",x,y,z,2*rx,.90,.78))
    for i in range(9200):
        x=rng.uniform(-103,117);y=rng.uniform(-16,32)
        if abs(x-river_center(y))<3.5 or abs(y-route_y(x))<1.37 or (-85<x<-17 and -6.32<y-route_y(x)<9):
            continue
        z=terrain(x,y);h=rng.uniform(.11,.45)
        st=rng.uniform(.015,.049)
        c=rng.choice(((.25,.41,.084),(.15,.36,.050),(.35,.46,.126)))
        mesh.tri((x-st,y,z),(x+st,y+.03,z),(x+.12,y+.10,z+h),c,8,(0,-.4,.7))
        if i%11==0:
            mesh.tri((x+.05,y,z+h*.76),(x+.19,y,z+h*.76),(x+.115,y+.07,z+h*1.03),
                     rng.choice(((.70,.39,.12),(.61,.32,.43),(.88,.73,.47))),8,(0,0,1))
    # Directional signs and a familiar lookout fence anchor the final reveal.
    for x,label_side in ((-21,1),(59,1),(92,1)):
        y=route_y(x)+1.72;z=terrain(x,y)
        mesh.box(x,y,z+.70,.105,.11,1.4,(.29,.16,.075),6)
        COLLIDERS.append(("trail sign",x+.17,y,z+.71,1.09,.14,1.55))
        mesh.box(x+.16,y,z+1.15,.81,.13,.21,(.25,.43,.34),6)
        mesh.tri((x+.56,y-.071,z+1.02),(x+.75,y-.071,z+1.15),(x+.56,y-.071,z+1.28),(.25,.43,.34),0,(0,-1,0))
    for i in range(11):
        x=91+i*.74;y=route_y(x)+2.08;z=terrain(x,y)
        mesh.box(x,y,z+.32,.10,.13,.72,(.30,.19,.107),6)
        mesh.box(x+.37,y,z+.63,.78,.09,.095,(.34,.21,.117),6)
        COLLIDERS.append(("lookout fence",x+.35,y,z+.32,.80,.14,.78))
    water=Mesh()
    for j in range(236):
        y=-28+j*.46
        for i in range(21):
            o=-4.28+i*(8.56/21)
            q=o+8.56/21
            a=(river_center(y)+o,y,-.29)
            b=(river_center(y)+q,y,-.29)
            c=(river_center(y+.46)+q,y+.46,-.29)
            d=(river_center(y+.46)+o,y+.46,-.29)
            water.quad(a,b,c,d,(.032,.205,.168),7)
    return mesh.array(),water.array(),np.asarray(SPRIGS,dtype="f4")
