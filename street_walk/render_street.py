"""Render the continuous street-walk lyric cut."""
import argparse
import bisect
import json
import math
import random
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
W,H,FPS=1280,720,24
LENGTH=189.949
INK="#382939"
skin="#bd785b"
skin_light="#e3a784"
skin_shadow="#985346"
robe="#648989"
robe_light="#8fae9f"
robe_dark="#476c70"
trim="#e4bc83"
slipper="#6a4a5d"
SPEED=143
CYCLE=1.16
FLOOR=899
KEYFRAMES=[
    (0,"wide"),(13,"track"),(27,"close"),(35,"track"),(51,"wide"),
    (66,"track"),(78,"wide"),(91,"close"),(102,"track"),
    (117,"wide"),(131,"track"),(147,"close"),(158,"wide"),(173,"track"),(182,"wide"),
]
BUBBLES=[
    (1.8,11.9,"fridge"),(15.8,22.3,"toaster"),(22.8,28.3,"kettle"),
    (33.8,37.5,"phone"),(46.0,51.2,"robot"),(52.0,58.9,"shoes"),
    (67.1,75.9,"plant"),(80.0,91.6,"sofa"),(94.5,102.0,"drone"),
    (110.5,116.1,"robot"),(131.1,136.3,"socks"),(137.6,143.1,"hologram"),
    (144.5,156.9,"glasses"),(161.0,163.7,"robot"),(175.0,186.4,"toaster"),
]


def font(size, italic=False):
    names=("LiberationSerif-Italic.ttf","Times New Roman Italic.ttf") if italic else ("DejaVuSans-Bold.ttf","Arial Bold.ttf")
    for name in names:
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def clamp(value, lower=0., upper=1.):
    return max(lower,min(upper,value))


def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)


def lerp(p,q,f):
    return (p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f)


def curve(points, n=12):
    a,b,c,d=points
    return [(u**3*a[0]+3*u*u*v*b[0]+3*u*v*v*c[0]+v**3*d[0],
             u**3*a[1]+3*u*u*v*b[1]+3*u*v*v*c[1]+v**3*d[1])
            for v in (i/n for i in range(n+1)) for u in (1-v,)]


def background():
    with Image.open(ROOT/"street.png") as atlas:
        half_w,half_h=atlas.width//2,atlas.height//2
        boxes=[(0,0,half_w-2,half_h-2),(half_w+2,0,atlas.width,half_h-2),
               (0,half_h+2,half_w-2,atlas.height),(half_w+2,half_h+2,atlas.width,atlas.height)]
        plates=[ImageOps.fit(atlas.crop(b).convert("RGB"),(1920,1080),Image.Resampling.LANCZOS) for b in boxes]
    order=[0,1,2,1,0,2,0,2,1,0,2,1,2,0,1,3,3]
    overlap=152
    step=1920-overlap
    strip=Image.new("RGB",(step*(len(order)-1)+1920,1080))
    ramp=Image.new("L",(1920,1080),255)
    ramp.paste(Image.linear_gradient("L").rotate(90).resize((overlap,1080)),(0,0))
    for i,j in enumerate(order):
        plate=plates[j]
        if i == len(order)-1:
            plate=plate.crop((1120,0,1470,1080)).resize((1920,1080),Image.Resampling.BICUBIC)
        elif (i*7)%5 in (2,3):
            plate=ImageOps.mirror(plate)
        strip.paste(plate,(i*step,0),ramp if i else None)
    return strip


def shadow_texture():
    stamp=Image.new("RGBA",(270,62))
    d=ImageDraw.Draw(stamp)
    d.ellipse((19,14,249,50),fill=(45,26,45,116))
    d.ellipse((74,23,219,41),fill=(52,30,43,116))
    return stamp.filter(ImageFilter.GaussianBlur(8))


def journey(t):
    # Ease the start and arrival, with a constant middle speed.
    a=1.6
    b=LENGTH-2.5
    if t<a:
        return SPEED*t*t/(2*a)
    if t<b:
        return SPEED*(t-a/2)
    q=min(t-b,LENGTH-1.0-b)
    r=LENGTH-1.0-b
    return SPEED*(b-a/2+q-q*q/(2*r))


def gait(distance, shift):
    # During stance, local x moves opposite the world travel at equal speed.
    # During swing, the foot clears the road and comes forward for the next heel strike.
    stride=SPEED*CYCLE
    f=(distance/stride+shift)%1
    contact=.62
    reach=contact*stride/2
    if f<contact:
        return reach-f*stride,0
    q=(f-contact)/(1-contact)
    return -reach+2*reach*smooth(q),31*math.sin(math.pi*q)**1.2


def knee_for(hip,ankle):
    dx,dy=ankle[0]-hip[0],ankle[1]-hip[1]
    length=max(1.,math.hypot(dx,dy))
    bend=max(3.,math.sqrt(max(0.,61**2-(length/2)**2)))
    return ((hip[0]+ankle[0])/2+dy/length*bend,
            (hip[1]+ankle[1])/2-dx/length*bend)


def vocals():
    data=json.loads((ROOT/"vocals.json").read_text())
    words=[w for s in data for w in s["words"] if w["end"]-w["start"]>.035]
    return [w["start"] for w in words],words


def mouth_shape(t, timing):
    starts,words=timing
    i=bisect.bisect_right(starts,t)-1
    if i<0 or t>=words[i]["end"]:
        return .05,.52
    w=words[i]
    phonetic=re.findall(r"[aeiouy]+|[bcdfghjklmnpqrstvwxz]+",w["word"].lower())
    if not phonetic:
        return .10,.6
    f=clamp((t-w["start"])/max(.09,w["end"]-w["start"]))
    k=min(len(phonetic)-1,int(f*len(phonetic)))
    g=phonetic[k]
    level=.28+.67*math.sin(math.pi*min(.98,max(.02,f)))**.5
    if re.fullmatch(r"[aeiouy]+",g):
        return level, .58 if "o" in g or "u" in g else .92
    if any(c in g for c in "bmp"):
        return .07,.78
    return .25+.25*level,.82


def actor(t,distance,zoom,timing,gesture=0.,pose_time=None):
    scale=1.25*zoom
    canvas=Image.new("RGBA",(round(500*scale),round(470*scale)))
    d=ImageDraw.Draw(canvas)
    ox,oy=247,416
    def p(pt):
        return round((ox+pt[0])*scale),round((oy+pt[1])*scale)
    def patch(pts,fill,edge=None,width=2.1):
        coords=[p(pt) for pt in pts]
        d.polygon(coords,fill=fill)
        if edge:
            d.line(coords+[coords[0]],fill=edge,width=max(1,round(width*scale)),joint="curve")
    def line(pts,fill,width=2,rounded=False):
        coords=[p(pt) for pt in pts]
        d.line(coords,fill=fill,width=max(1,round(width*scale)),joint="curve")
        if rounded:
            ra=width/2
            for xx,yy in (pts[0],pts[-1]):
                d.ellipse((*p((xx-ra,yy-ra)),*p((xx+ra,yy+ra))),fill=fill)
    def oval(a,b,c,e,fill,edge=None,width=1.8):
        d.ellipse((*p((a,b)),*p((c,e))),fill=fill,outline=edge,width=max(1,round(width*scale)))
    def shape(start,segments,fill,edge=None,width=2):
        data=[start]
        for b,c,e in segments:
            data.extend(curve((data[-1],b,c,e))[1:])
        patch(data,fill,edge,width)

    phase=2*math.pi*distance/(SPEED*CYCLE)
    pose_time=t if pose_time is None else pose_time
    movement=smooth(pose_time/1.6)*smooth((LENGTH-pose_time-1)/1.5)
    bob=(4*math.cos(2*phase)+1.5*math.sin(phase))*movement
    lean=3.3*math.sin(phase)*movement
    torso_x=lean
    hip_y=-122+bob
    shoulder_y=-224+bob
    sway=7*math.sin(phase-.36)*movement
    close=zoom>1.22
    if close:
        head_angle=.45+.17*math.sin(phase*.34)
    else:
        head_angle=.11+.11*math.sin(phase*.47)
    hx=14+lean*.48-8*head_angle
    hy=-261+bob
    for side in (0,1):
        dx,lift=gait(distance,side*.5)
        dx*=movement
        lift*=movement
        xfoot=dx+(-3 if side==0 else 5)
        anchor=(xfoot,-9-lift)
        thigh=(torso_x-5+side*10,hip_y)
        knee=knee_for(thigh,anchor)
        color="#7b687e" if side==0 else "#a08a9a"
        line([thigh,knee,anchor],INK,24,True)
        line([thigh,knee,anchor],color,19,True)
        line([(knee[0]+4,knee[1]+5),(anchor[0]+3,anchor[1]-3)],"#ba9da7" if side else "#947e96",2)
        xh,yh=anchor
        shape((xh-11,yh),[
            ((xh-12,yh-8),(xh-1,yh-9),(xh+4,yh-5)),
            ((xh+15,yh-5),(xh+25,yh-7),(xh+28,yh+1)),
            ((xh+31,yh+8),(xh+25,yh+9),(xh+19,yh+9)),
            ((xh+6,yh+9),(xh-8,yh+9),(xh-11,yh+6))],slipper,INK)
        line([(xh-8,yh+7),(xh+9,yh+8),(xh+25,yh+6)],trim,2.3,True)

    def arm(side,front):
        anchor=(torso_x+side*(13 if front else 8),shoulder_y+4)
        swing=(30*math.sin(phase + (math.pi if front else 0)))*movement
        elbow=(anchor[0]+swing*.63-4,anchor[1]+43)
        hand=(anchor[0]+swing+10,anchor[1]+75-abs(swing)*.35)
        if front and gesture:
            elbow=lerp(elbow,(anchor[0]+34,anchor[1]+16),gesture)
            hand=lerp(hand,(anchor[0]+70+5*math.sin(t*9),anchor[1]-23),gesture)
        path=curve((anchor,(elbow[0]-2,elbow[1]-20),(elbow[0]-6,elbow[1]+7),hand),16)
        line(path,INK,30 if front else 25,True)
        line(path,robe if front else robe_dark,25 if front else 21,True)
        line(path[2:10],robe_light if front else "#6b9392",4,True)
        line(path[-4:],trim,19 if front else 16,True)
        oval(hand[0]-5,hand[1]-2,hand[0]+12,hand[1]+16,skin_light if front else skin,INK,1.4)
        line([(hand[0]+2,hand[1]+6),(hand[0]+7,hand[1]+9)],skin_shadow,1.4)

    arm(-1,False)
    waist=torso_x-4
    hem=-95+bob
    shape((torso_x-25,shoulder_y-9),[
        ((torso_x-22,shoulder_y-23),(torso_x+11,shoulder_y-24),(torso_x+27,shoulder_y-8)),
        ((torso_x+38,shoulder_y+15),(waist+18,hip_y-24),(waist+23,hip_y-16)),
        ((waist+24,hip_y+1),(37+sway,hem-15),(42+sway,hem+1)),
        ((26+sway,hem+18),(-20+sway,hem+19),(-44+sway,hem+7)),
        ((-38+sway,hem-12),(waist-23,hip_y-10),(waist-23,hip_y-26)),
        ((waist-33,hip_y-48),(torso_x-37,shoulder_y+10),(torso_x-25,shoulder_y-9))
    ],robe,INK,2.8)
    shape((torso_x+7,shoulder_y-17),[
        ((torso_x+16,shoulder_y+2),(waist+15,hip_y-46),(waist+7,hip_y-27)),
        ((waist+6,hip_y-8),(19+sway,hem-2),(31+sway,hem+9)),
        ((20+sway,hem+16),(3+sway,hem+14),(-2+sway,hem+14)),
        ((-2+sway,hem-10),(waist+1,hip_y-22),(waist-4,hip_y-37)),
        ((waist-5,hip_y-48),(torso_x+2,shoulder_y+5),(torso_x+7,shoulder_y-17))
    ],robe_light)
    for i in range(3):
        lx=sway-29+12*i
        line(curve(((waist-13+i*7,hip_y-12),(lx,hem-21),(lx-1,hem-3),(lx,hem+4))),robe_dark,1.8)
    line(curve(((torso_x-20,shoulder_y-10),(torso_x-11,shoulder_y+8),(waist+9,hip_y-55),(waist+10,hip_y-31))),trim,5,True)
    line(curve(((torso_x+22,shoulder_y-10),(torso_x+14,shoulder_y+5),(waist+4,hip_y-62),(waist-2,hip_y-54))),"#f4c89b",4,True)
    line(curve(((waist-24,hip_y-27),(waist-9,hip_y-36),(waist+10,hip_y-30),(waist+24,hip_y-28))),"#3f6160",10,True)
    line([(waist-23,hip_y-29),(waist+23,hip_y-26)],trim,5,True)
    line(curve(((waist+13,hip_y-26),(waist+33,hip_y-19),(waist+22+sway,hip_y-6),(waist+30+sway,hip_y+12))),trim,5,True)
    line(curve(((waist+12,hip_y-25),(waist+4,hip_y-18),(waist+13+sway,hip_y-8),(waist+5+sway,hip_y+7))),"#f5cea9",4,True)
    for i in range(5):
        gx=23+sway-7*i
        oval(gx,hem+7,gx+2.5,hem+10,trim)
    arm(1,True)

    oval(hx-17,hy+12,hx+13,hy+33,skin,INK)
    # The same hair silhouette, jaw, eyes and nose construction are used throughout.
    shape((hx-25,hy-35),[
        ((hx-15,hy-48),(hx+9,hy-47),(hx+28,hy-35)),
        ((hx+37,hy-30),(hx+33,hy-16),(hx+39,hy-8)),
        ((hx+49-head_angle*11,hy-2),(hx+49-head_angle*11,hy+1),(hx+37,hy+4)),
        ((hx+39,hy+22),(hx+21,hy+27),(hx+7,hy+25)),
        ((hx-10,hy+23),(hx-29,hy+10),(hx-31,hy-6)),
        ((hx-36,hy-15),(hx-36,hy-28),(hx-25,hy-35))
    ],skin_light,INK,2.4)
    shape((hx-28,hy-33),[
        ((hx-11,hy-27),(hx-7,hy-11),(hx-8,hy+10)),
        ((hx-1,hy+17),(hx+7,hy+22),(hx+24,hy+24)),
        ((hx-1,hy+35),(hx-29,hy+12),(hx-31,hy-3)),
        ((hx-37,hy-11),(hx-34,hy-25),(hx-28,hy-33))
    ],skin)
    oval(hx-22,hy-9,hx-5,hy+9,skin_light,INK,1.55)
    line(curve(((hx-17,hy-2),(hx-15,hy-7),(hx-9,hy-2),(hx-13,hy+3))),skin_shadow,1.7)
    shape((hx-31,hy-9),[
        ((hx-35,hy-29),(hx-42,hy-44),(hx-25,hy-52)),
        ((hx-18,hy-65),(hx+3,hy-62),(hx+13,hy-62)),
        ((hx+26,hy-68),(hx+44,hy-60),(hx+43,hy-48)),
        ((hx+51,hy-44),(hx+48,hy-31),(hx+33,hy-28)),
        ((hx+26,hy-27),(hx+20,hy-32),(hx+12,hy-26)),
        ((hx+2,hy-21),(hx-3,hy-13),(hx-8,hy-9)),
        ((hx-13,hy-14),(hx-24,hy-15),(hx-31,hy-9))
    ],"#32252e",INK,2)
    for shift in (0,5,10):
        line(curve(((hx-27+shift,hy-42),(hx-9,hy-60+shift),(hx+15,hy-45+shift),(hx+36,hy-54+shift))),
             "#5b3b38" if shift else "#775149",2.4,True)
    ex=hx+22-head_angle*7
    if head_angle>.35:
        oval(hx+30,hy-16,hx+37,hy-8,"#f6decc",INK,1)
        oval(hx+34,hy-15,hx+37,hy-8,"#3d2932")
    if (t+.51)%4.71<.10:
        line([(ex-8,hy-13),(ex+4,hy-13)],INK,2)
    else:
        oval(ex-8,hy-19,ex+6,hy-8,"#fff0db",INK,1.4)
        oval(ex-1,hy-18,ex+6,hy-8,"#4f342f")
        oval(ex+1,hy-17,ex+3,hy-15,"#fff6e2")
    line(curve(((ex-9,hy-22),(ex-4,hy-26),(ex+3,hy-26),(ex+8,hy-23))),"#50322e",2.1)
    oval(ex-9,hy-6,ex-1,hy-2,"#d39275")
    level,wide=mouth_shape(t,timing)
    mx=hx+26-head_angle*4
    mw=6+wide*14
    mh=2+level*13
    oval(mx-mw*.55,hy+8,mx+mw*.55,hy+8+mh,"#622e41",INK,1.25)
    if mh>7:
        oval(mx-mw*.31,hy+9,mx+mw*.42,hy+11.4,"#ffe0ce")
        oval(mx-mw*.28,hy+6+mh,mx+mw*.26,hy+7+mh,"#ce7d84")
    return canvas,(round(ox*scale),round(oy*scale))


def bubble_art(kind):
    image=Image.new("RGBA",(310,205))
    d=ImageDraw.Draw(image)
    d.rounded_rectangle((19,15,294,172),radius=60,fill=(37,22,45,62))
    d.rounded_rectangle((10,8,286,165),radius=59,fill="#fae3cb",outline="#64465f",width=3)
    d.ellipse((29,153,65,180),fill="#fae3cb",outline="#64465f",width=2)
    d.ellipse((15,177,34,192),fill="#fae3cb",outline="#64465f",width=2)
    d.ellipse((116,18,231,139),fill="#ead3d7")
    c="#6c577a"
    pale="#cab7ca"
    dark="#47364f"
    gold="#e1a056"
    green="#6f9581"
    X,Y=147,77
    def rect(x,y,w,h,fill,r=7):
        d.rounded_rectangle((X+x,Y+y,X+x+w,Y+y+h),r,fill=fill,outline=dark,width=2)
    def line(points,fill=dark,w=3):
        d.line([(X+x,Y+y) for x,y in points],fill=fill,width=w,joint="curve")
    def ell(x,y,w,h,fill,outline=None):
        d.ellipse((X+x,Y+y,X+x+w,Y+y+h),fill=fill,outline=outline,width=2)
    def poly(points,fill):
        d.polygon([(X+x,Y+y) for x,y in points],fill=fill)
    if kind=="fridge":
        rect(-44,-53,60,113,pale,11)
        line([(-43,-13),(15,-13)])
        line([(-31,3),(-31,20)],c,5)
        ell(-27,-38,8,10,dark);ell(-8,-36,8,10,dark)
        line([(-29,-40),(-18,-44)]);line([(-10,-42),(2,-38)])
        poly([(18,25),(52,8),(73,39),(24,49)],gold)
        for xx,yy in ((28,30),(43,24),(54,32),(39,41)):
            ell(xx,yy,5,5,"#ba7846")
    elif kind=="toaster":
        rect(-58,-7,101,57,"#d48883",13)
        rect(-45,-27,31,26,"#f0bc7a",8)
        rect(-12,-30,32,29,"#edaa6d",8)
        line([(32,12),(45,12)],dark,5)
        ell(-45,27,8,8,gold)
        rect(38,-43,43,31,"#f8d4a1",8)
        d.arc((X+48,Y-58,X+71,Y-34),180,365,fill=dark,width=4)
        ell(55,-34,8,8,dark)
    elif kind=="kettle":
        ell(-35,-30,73,76,"#ad91ac",dark)
        d.arc((X+19,Y-25,X+64,Y+32),265,97,fill=dark,width=7)
        poly([(-34,9),(-55,-13),(-61,-23),(-31,-11)],c)
        rect(-19,-38,38,12,c,5)
        for x in (-14,4,22):
            line([(x,-41),(x+3,-52),(x,-61)],"#aa829c",2)
    elif kind=="phone":
        rect(-27,-51,53,103,c,10);rect(-21,-42,41,75,"#fff0d8",5)
        rect(-13,-17,25,22,"#c291aa",5);line([(-14,-10),(11,-10)])
        ell(-4,39,8,8,trim)
        rect(23,22,55,25,pale,10)
    elif kind=="robot":
        rect(-33,-40,59,43,pale,8);rect(-23,5,42,37,c,7)
        line([(-2,-40),(-2,-53)],c,3);ell(-6,-58,9,9,gold)
        ell(-22,-24,9,9,dark);ell(6,-24,9,9,dark)
        line([(-13,-9),(8,-9)])
        line([(-25,12),(-43,20),(-53,38)],c,8);line([(17,11),(39,21),(52,33)],c,8)
        rect(-58,39,115,13,"#9b786c",4)
        rect(24,29,41,10,"#cb8b9c",4);rect(27,19,34,10,"#78a09c",4)
    elif kind=="shoes":
        poly([(-62,7),(-45,-20),(-25,-13),(-17,5),(17,17),(23,32),(-64,32)],c)
        rect(-65,28,90,11,pale,5)
        for y in (-12,-2,8):
            line([(-39,y),(-24,y+3)],gold,2)
        for k in range(4):
            line([(35+k*9,-29+k*8),(43+k*9,-22+k*8)],green,4)
        ell(64,2,10,10,"#bb657a")
    elif kind=="plant":
        poly([(-29,23),(32,23),(22,56),(-20,56)],"#be806c")
        rect(-34,16,69,12,"#d59772",4)
        line([(0,16),(1,-38)],green,4)
        for xx,yy in [(-34,-31),(3,-45),(-25,-10),(5,-22)]:
            ell(xx,yy,33,13,green,dark)
        rect(46,-43,48,29,"#d9adc2",8)
        for j,color in enumerate(("#52688a","#f8e7d6","#bc777f")):
            d.rectangle((X+55+j*9,Y-35,X+64+j*9,Y-23),fill=color)
    elif kind=="sofa":
        rect(-62,-20,119,56,"#bc7f99",15)
        rect(-68,12,132,25,"#d6a0b7",9)
        line([(-7,-17),(-7,11)],c,2)
        ell(-52,32,22,22,dark);ell(36,32,22,22,dark)
        line([(-83,-6),(-65,-6)],gold,3);line([(-92,5),(-72,5)],gold,3)
    elif kind=="drone":
        rect(-25,-13,52,24,pale)
        line([(-20,-5),(-55,-27),(-70,-27)],c,6);line([(20,-5),(55,-27),(70,-27)],c,6)
        line([(-78,-30),(-40,-30)],dark,3);line([(41,-30),(79,-30)],dark,3)
        ell(-4,-5,11,10,dark)
        ell(23,26,19,18,gold,dark);line([(42,36),(69,36),(69,44)],gold,5)
    elif kind=="socks":
        poly([(-47,-40),(-14,-40),(-15,14),(9,24),(6,42),(-22,46),(-51,25)],"#ad7f99")
        poly([(1,-47),(34,-47),(34,5),(62,17),(59,37),(29,39),(0,17)],green)
        rect(-46,-43,32,12,pale,3);rect(1,-50,34,12,pale,3)
        ell(47,-22,27,27,gold)
        line([(53,-10),(59,-5),(68,-15)],"#fff0d8",3)
    elif kind=="hologram":
        rect(-58,41,111,14,c,4)
        ell(-35,-51,38,42,"#a894c2")
        poly([(-15,-5),(11,25),(-50,25)],"#a894c2")
        line([(-16,30),(-22,47)],c,4)
        for k in range(4):
            line([(-52,-27+k*11),(37,-27+k*11)],"#d2bddc",2)
    elif kind=="glasses":
        ell(-58,-14,46,34,pale,dark);ell(9,-14,46,34,pale,dark)
        line([(-12,0),(-3,-6),(8,0)],dark,4)
        line([(-56,-1),(-70,-13),(-77,-11)],dark,3)
        line([(55,-1),(69,-13),(75,-11)],dark,3)
        line([(45,-30),(45,-51)],gold,3);line([(36,-40),(55,-40)],gold,3)
    return image


def title():
    img=Image.new("RGBA",(650,169))
    d=ImageDraw.Draw(img)
    d.rounded_rectangle((4,4,640,164),radius=14,fill=(39,25,48,178))
    f=font(66,True)
    d.text((27,5),"Tomorrow in a",font=f,fill="#ffeed9")
    d.text((27,69),"Dressing Gown",font=f,fill="#ffeed9")
    d.line((32,149,164,149),fill="#eab783",width=2)
    return img


def opacity(img,a):
    if a>=.998:
        return img
    target=img.copy()
    target.putalpha(img.getchannel("A").point(lambda v:round(v*a)))
    return target


def compositor(t,strip,shade,bubbles,timing,opening):
    shot=bisect.bisect_right(KEYFRAMES,(t,"z"))-1
    mark,kind=KEYFRAMES[shot]
    zoom={"wide":.76,"track":1.02,"close":1.60}[kind]
    distance=journey(t)
    look=distance+1480
    screen_x={"wide":426,"track":460,"close":478}[kind]
    foot_y={"wide":587,"track":605,"close":702}[kind]
    if t<7:
        screen_x=765
    elif t<13:
        screen_x=765-339*smooth((t-7)/6)
    # This transform uses a single traveled world coordinate for every cut.
    left=look-screen_x/zoom
    top=FLOOR-foot_y/zoom
    base=strip.transform((W,H),Image.Transform.AFFINE,
                         (1/zoom,0,left,0,1/zoom,top),Image.Resampling.BILINEAR)
    shadow=shade.resize((round(shade.width*zoom),round(shade.height*zoom)),Image.Resampling.BILINEAR)
    base.paste(shadow,(round(screen_x-shadow.width*.52),round(foot_y-shadow.height*.50)),shadow)
    if kind=="close":
        foot_y+=35
    sprite,anchor=actor(t,distance,zoom,timing)
    sprite=sprite.resize((round(sprite.width/1.25),round(sprite.height/1.25)),Image.Resampling.LANCZOS)
    base.paste(sprite,(round(screen_x-anchor[0]/1.25),round(foot_y-anchor[1]/1.25)),sprite)
    active=next(((a,b,k) for a,b,k in BUBBLES if a<=t<b),None)
    if active:
        a,b,k=active
        alpha=smooth((t-a)/.48)*smooth((b-t)/.60)
        img=opacity(bubbles[k],alpha)
        bx=max(857 if t<8 else 750,round(screen_x+156))
        by=127 if kind=="wide" else 103
        base.paste(img,(bx,round(by+3*math.sin(t*3))),img)
    if t<7.3:
        img=opacity(opening,smooth(t/.65)*smooth((7.3-t)/1.2))
        base.paste(img,(40,99),img)
    if t>LENGTH-2:
        base=Image.blend(base,Image.new("RGB",(W,H),"#21172a"),smooth((t-(LENGTH-2))/2))
    return base


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--still",type=float)
    parser.add_argument("--output",type=Path,default=ROOT/"Tomorrow_in_a_Dressing_Gown_Street_Walk.mp4")
    parser.add_argument("--start",type=float,default=0)
    parser.add_argument("--end",type=float,default=LENGTH)
    args=parser.parse_args()
    strip=background()
    stamps={k:bubble_art(k) for _,_,k in BUBBLES}
    shade=shadow_texture()
    timing=vocals()
    opening=title()
    if args.still is not None:
        compositor(args.still,strip,shade,stamps,timing,opening).save(args.output)
        return
    command=["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0",
             "-ss",str(args.start),"-i",str(ROOT.parent/"song.mp3"),
             "-map","0:v:0","-map","1:a:0","-vf",
             f"setpts=PTS+{args.start}/TB,ass=lyrics.ass,setpts=PTS-{args.start}/TB",
             "-c:v","libx264","-preset","fast","-threads","4","-crf","18","-pix_fmt","yuv420p",
             "-c:a","aac","-b:a","256k","-t",str(args.end-args.start),
             "-movflags","+faststart",str(args.output.resolve())]
    with subprocess.Popen(command,stdin=subprocess.PIPE,cwd=ROOT) as encoder:
        for frame in range(math.ceil((args.end-args.start)*FPS)):
            t=args.start+frame/FPS
            encoder.stdin.write(compositor(t,strip,shade,stamps,timing,opening).tobytes())
            if frame%(FPS*20)==0:
                print(f"Rendered {t:.1f}s",flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoder failed")


if __name__=="__main__":
    main()
