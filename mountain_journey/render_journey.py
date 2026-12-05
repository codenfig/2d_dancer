"""Composite the continuous Tomorrow in a Dressing Gown journey."""
import argparse
import bisect
import math
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from street_walk import render_street as singer
W,H,FPS=1280,720,24
FRAMES=4559
SPEED=singer.SPEED
STAGES=(0, 25, 65, 108, 148)
CUTS=[(3.0,6.4,0),(18.5,21.6,1),(46.5,50.8,2),(96.1,99.45,3)]
SHOTS=[(0,.8),(12,1.03),(23,.8),(25,.81),(30,1.09),(34,1.57),(39,1.01),
       (52,1.08),(57,1.46),(62,.8),(65,.8),(73,1.02),(81,.80),
       (89,1.50),(103,.82),(108,.8),(116,1.02),(126,1.41),(136,.83),
       (148,.80),(153,1.10),(157,1.55),(164,.90),(174,1.49),(182,.8)]
PLACEMENTS=[(30,36,"phone"),(52,61,"delivery"),(79,91,"survey"),(151,165,"hiker")]
PLATE_W=1700
PLATE_H=1080
REPEAT=1590
FLOORS=(905,875,505,851,851)
FONT=singer.font(29)
TITLE=singer.font(56,True)
DARK="#4a364d"
CREAM="#fde4c8"
GOLD="#d49652"
TEAL="#638c8c"


def atlas(path):
    with Image.open(path) as img:
        x,y=img.width//2,img.height//2
        return [img.crop(box).convert("RGB") for box in
                ((0,0,x-2,y-2),(x+2,0,img.width,y-2),
                 (0,y+2,x-2,img.height),(x+2,y+2,img.width,img.height))]


def motion_clock(t):
    freeze=sum(max(0,min(t,b)-a) for a,b,_ in CUTS if t>a)
    return t-freeze


def distance(t):
    # Keep the next on-street pose at the exact point reached before the fantasy.
    def stop_progress(a,b):
        return max(0,min(t,b)-a)
    pause=stop_progress(56.8,57.5)+stop_progress(157.8,159.05)
    clock=max(0.,min(motion_clock(t)-pause,motion_clock(187.4)-1.95))
    if clock < 1.1:
        clock=.5*clock*clock/1.1
    else:
        clock-=.55
    return clock*SPEED


def strips(pictures):
    overlap=PLATE_W-REPEAT
    mask=Image.new("L",(PLATE_W,PLATE_H),255)
    mask.paste(Image.linear_gradient("L").rotate(90).resize((overlap,PLATE_H)),(0,0))
    street=atlas(ROOT.parent/"street_walk"/"street.png")
    result=[]
    for index,picture in enumerate(pictures):
        length=(STAGES[index+1] if index<4 else FRAMES/FPS)-STAGES[index]
        width=math.ceil((length*SPEED+3200)/REPEAT)*REPEAT+PLATE_W
        plate=ImageOps.fit(picture,(PLATE_W,PLATE_H),Image.Resampling.LANCZOS)
        mirror=ImageOps.mirror(plate)
        strip=Image.new("RGB",(width,PLATE_H))
        for i,x in enumerate(range(0,width,REPEAT)):
            if index==0:
                tile=ImageOps.fit(street[i%3],(PLATE_W,PLATE_H),Image.Resampling.LANCZOS)
            else:
                tile=plate if i%2==0 else mirror
            strip.paste(tile,(x,0),None if not i else mask)
        result.append(strip)
    return result


def blend(img,x,y):
    sprite,x0,y0=img
    return round(x-x0),round(y-y0)


def props():
    def make(kind,step=0):
        image=Image.new("RGBA",(330,340))
        d=ImageDraw.Draw(image)
        # Drawing coordinates share a fixed road anchor at (165, 310).
        def line(pts,col,w=3):
            d.line(pts,fill=col,width=w,joint="curve")
        def box(bounds,col,r=8):
            d.rounded_rectangle(bounds,r,fill=col,outline=DARK,width=3)
        def ellipse(bounds,col):
            d.ellipse(bounds,fill=col,outline=DARK,width=2)
        def poly(pts,col):
            d.polygon(pts,fill=col,outline=DARK,width=2)
        if kind in ("phone","worker","hiker"):
            coat={"phone":"#bc766e","worker":"#859a6a","hiker":"#8c7495"}[kind]
            pants={"phone":"#65536f","worker":"#546879","hiker":"#776257"}[kind]
            d.ellipse((92,301,229,323),fill=(50,32,38,90))
            a=round(17*math.sin(step*math.tau/8))
            b=round(11*max(0,math.sin(step*math.tau/8)))
            line([(155,210),(141+a//2,254),(138+a,301-b)],DARK,28)
            line([(155,210),(141+a//2,254),(138+a,301-b)],pants,22)
            line([(174,209),(181-a//2,257),(192-a,302)],DARK,28)
            line([(174,209),(181-a//2,257),(192-a,302)],pants,22)
            box((116+a,296-b,150+a,310-b),"#567075",6)
            box((181-a,296,215-a,310),"#567075",6)
            if kind=="hiker":
                box((106,132,149,222),"#c88668",13)
            poly([(139,128),(188,128),(202,206),(181,232),(136,228),(126,197)],coat)
            line([(149,145),(150,207)],"#e0b08d",2)
            ellipse((139,66,187,128),"#cf906d")
            ellipse((134,61,188,96),DARK)
            poly([(159,79),(184,71),(191,85),(190,98),(182,91),(172,94)],DARK)
            ellipse((174,93,179,99),DARK)
            line([(178,114),(186,112)],"#874e4e",2)
            if kind=="worker":
                box((128,75,197,85),"#d4aa67",4)
                box((140,61,182,81),"#b28c5c",6)
            line([(182,144),(208,177),(233,154)],DARK,20)
            line([(182,144),(208,177),(233,154)],coat,16)
            ellipse((225,144,242,161),"#cf906d")
            box((223,123,239,151),"#565774",3)
            line([(226,127),(235,127)],"#a2e9e4",3)
        elif kind=="delivery":
            d.ellipse((66,288,257,320),fill=(50,32,38,90))
            ellipse((91,275,131,315),DARK)
            ellipse((199,275,239,315),DARK)
            box((80,218,249,293),"#d19d6c",14)
            box((99,185,224,236),"#8eaeb0",13)
            box((112,196,201,225),"#465a70",9)
            for x in (140,170):
                ellipse((x,204,x+9,213),"#e9f1c0")
            line([(165,187),(165,161)],DARK,4)
            ellipse((159,151,171,164),"#eebe75")
            box((124,244,195,274),"#edc99d",7)
            line([(157,244),(157,274)],GOLD,5)
        elif kind=="drone":
            box((123,83,206,116),"#8999b2",12)
            line([(127,97),(82,63),(55,63)],DARK,7)
            line([(203,96),(245,63),(276,63)],DARK,7)
            line([(49,60),(103,60)],"#9da6c1",5)
            line([(232,60),(285,60)],"#9da6c1",5)
            ellipse((155,94,175,114),"#9fddd3")
            d.polygon([(151,115),(179,115),(247,221),(75,221)],fill=(140,231,230,74))
            d.arc((77,192,251,237),0,360,fill=(133,231,233,149),width=3)
        elif kind=="sign":
            box((153,151,166,309),"#927657",3)
            poly([(91,149),(231,149),(251,169),(231,190),(91,190)],"#6c957b")
            line([(201,168),(230,168)],CREAM,5)
            line([(218,158),(229,168),(218,178)],CREAM,4)
            poly([(109,177),(122,158),(135,177)],CREAM)
            box((105,201,222,240),"#ad746e",4)
            d.text((118,207),"CLOSED",font=singer.font(21),fill=CREAM)
        return image
    items={kind:make(kind) for kind in ("phone","worker","hiker","delivery","drone","sign")}
    for kind in ("phone","worker","hiker"):
        items.update({(kind,step):make(kind,step) for step in range(8)})
    return items


def signed_panel(text, tone):
    img=Image.new("RGBA",(369,78))
    d=ImageDraw.Draw(img)
    d.rounded_rectangle((3,2,365,73),radius=16,fill=(42,30,47,229),outline=tone,width=2)
    d.text((20,19),text,font=FONT,fill="#ffeccd")
    return img


def world_origin(t):
    return 1230+distance(t)-distance(STAGES[bisect.bisect_right(STAGES,t)-1])


def scene_objects(base,t,stage,project,zoom,stamps,panels):
    floor=FLOORS[stage]
    def place(kind,world,floor,adjust=0,flip=False):
        x,y=project(world,floor)
        image=stamps[kind]
        if flip:
            image=ImageOps.mirror(image)
        w,h=image.size
        size=(max(1,round(w*zoom)),max(1,round(h*zoom)))
        if x<-size[0] or x>W+size[0]:
            return
        image=image.resize(size,Image.Resampling.BILINEAR)
        base.paste(image,(round(x-size[0]/2),round(y-310*zoom+adjust)),image)
    if stage==1:
        for i in range(5):
            base_mark=world_origin(26+7*i)
            place(("worker" if i%2==0 else "hiker",(int(t*8)+2*i)%8),base_mark+(36 if i%2 else -25)*(t-26-7*i),
                  floor-39-i%2*15,flip=i%2==0)
        center=world_origin(32.3)
        place(("phone",int(t*9)%8),center-87*(t-32.3),floor-30,flip=True)
        center=world_origin(57.05)
        place("delivery",center+121+69*max(0,t-58.3),floor-56)
        if 55.55<t<59.05:
            x,y=project(center+80,floor-251)
            img=panels["yield"]
            base.paste(img,(max(605,min(895,round(x-80))),max(65,round(y-60))),img)
    if stage==2:
        center=world_origin(83.0)
        place("worker",center+85,floor-28)
        place("drone",center+317+145*math.sin((t-77)*.61),floor+420,
              -35+7*math.sin(t*3.6))
    if stage==4:
        center=world_origin(159.2)
        move=104*max(0,t-161) if t<165 else 416-35*(t-165)
        place("sign",center+207,floor-37)
        hiker=("hiker",int(t*8)%8) if t>161 else "hiker"
        place(hiker,center+117+move,floor-24,flip=t<160.75)
        if 155.0<t<157.8:
            img=panels["closed"]
            base.paste(img,(749,81),img)


def natural_motion(base,t,stage,zoom,project):
    d=ImageDraw.Draw(base,"RGBA")
    if stage==2:
        # Reflections move in opposite bands under the deck.
        for i in range(52):
            wx=(i*297+t*(24+11*(i%3)))%11200
            wy=854+(i*41)%208
            x,y=project(wx,wy)
            if 0<x<W and 0<y<H:
                n=5+(i*9)%23
                d.line((x,y,x+n*zoom,y-1),fill=(196,237,235,48+(i%3)*13),width=2)
    if stage in (3,4):
        # Foreground seeds and leaves drift independently of the camera.
        for i in range(19):
            x=(i*179+t*(9+i%10)+29*math.sin(.7*t+i))%(W+60)-30
            y=(i*97+t*(3+i%4))%(H-95)
            col=(227,186,117,91) if i%2 else (162,174,108,117)
            d.ellipse((x,y,x+3+i%4,y+1+i%3),fill=col)
    if stage in (2,4):
        for i in range(4):
            x=((t*34+i*41)%(W+160))-80
            y=101+i*18+18*math.sin(t*.7+i*.8)
            lift=2+7*abs(math.sin(t*5+i))
            d.line((x-9,y-lift,x,y,x+9,y-lift*.8),fill=(58,45,72,180),width=2)
    if stage==3:
        x=1030-(t-125)*33
        if 124<t<131:
            y=518+7*math.sin((t-124)*7)
            d.ellipse((x,y,x+30,y+13),fill=(112,77,68,225))
            d.ellipse((x+20,y-8,x+31,y+5),fill=(112,77,68,225))
            d.ellipse((x-9,y-15,x+6,y+7),fill=(131,92,73,220))


def fantasy(illustration,progress):
    w=illustration.width
    h=illustration.height
    scale=1+.050*progress
    view_w,view_h=w/scale,h/scale
    x=(w-view_w)*.54
    y=(h-view_h)*.53
    return illustration.transform((W,H),Image.Transform.EXTENT,
                                  (x,y,x+view_w,y+view_h),Image.Resampling.BICUBIC)


def compose(t,plates,visions,timing,shadow,stamps,bubbles,panels):
    for start,end,index in CUTS:
        if start<=t<end:
            return fantasy(visions[index],(t-start)/(end-start))
    stage=bisect.bisect_right(STAGES,t)-1
    mark,zoom=SHOTS[bisect.bisect_right(SHOTS,(t,10.))-1]
    foot_x=470 if zoom>1.25 else (440 if zoom>1 else 410)
    foot_y=726 if zoom>1.25 else (605 if zoom>1 else 585)
    hero=world_origin(t)
    left=hero-foot_x/zoom
    floor=FLOORS[stage]
    top=max(0,min(PLATE_H-H/zoom,floor-foot_y/zoom))
    def project(x,y):
        return ((x-left)*zoom,(y-top)*zoom)
    base=plates[stage].transform((W,H),Image.Transform.AFFINE,
                                 (1/zoom,0,left,0,1/zoom,top),Image.Resampling.BILINEAR)
    natural_motion(base,t,stage,zoom,project)
    scene_objects(base,t,stage,project,zoom,stamps,panels)
    x,y=project(hero,floor)
    shade=shadow.resize((round(shadow.width*zoom),round(shadow.height*zoom)),Image.Resampling.BILINEAR)
    base.paste(shade,(round(x-shade.width*.52),round(y-shade.height*.52)),shade)
    gesture=0.
    for a,b in ((30.0,32.4),(56.9,57.85),(157.2,160.3)):
        if a<t<b:
            gesture=singer.smooth((t-a)/.34)*singer.smooth((b-t)/.38)
    cutoff=min(motion_clock(t),singer.LENGTH)
    if t>186.4:
        cutoff=singer.LENGTH-(189.95-t)*.70
    actor,anchor=singer.actor(t,distance(t),zoom,timing,gesture=gesture,pose_time=cutoff)
    actor=actor.resize((round(actor.width/1.25),round(actor.height/1.25)),Image.Resampling.LANCZOS)
    base.paste(actor,(round(x-anchor[0]/1.25),round(y-anchor[1]/1.25)),actor)
    for a,b,name in singer.BUBBLES:
        if a<t<b and not (30<t<36 or 52<t<61 or 79<t<91 or 151<t<165):
            opacity=singer.smooth((t-a)/.48)*singer.smooth((b-t)/.58)
            art=singer.opacity(bubbles[name],opacity)
            base.paste(art,(796,104),art)
            break
    if t<2.8:
        overlay=Image.new("RGBA",(W,H))
        d=ImageDraw.Draw(overlay)
        a=round(235*singer.smooth(t/.34)*singer.smooth((2.8-t)/.39))
        d.rounded_rectangle((615,89,1212,255),radius=17,fill=(48,32,53,int(a*.70)))
        d.text((643,103),"Tomorrow in a",font=TITLE,fill=(255,238,217,a))
        d.text((643,162),"Dressing Gown",font=TITLE,fill=(255,238,217,a))
        base.paste(overlay,(0,0),overlay)
    if t>187.9:
        base=Image.blend(base,Image.new("RGB",base.size,"#30243d"),singer.smooth((t-187.9)/2.03))
    return base


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-frame",type=int,default=0)
    parser.add_argument("--to-frame",type=int,default=FRAMES)
    parser.add_argument("--still",type=float)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    locations=atlas(ROOT/"locations.png")
    intro=atlas(ROOT.parent/"street_walk"/"street.png")[0]
    plates=strips([intro,*locations])
    visions=[ImageOps.fit(p,(W,H),Image.Resampling.LANCZOS) for p in atlas(ROOT/"imagined.png")]
    timing=singer.vocals()
    shadow=singer.shadow_texture()
    stamps=props()
    bubbles={name:singer.bubble_art(name) for _,_,name in singer.BUBBLES}
    panels={"yield":signed_panel("ROBOT YIELDS", "#e0bf84"),"closed":signed_panel("AI ROUTE ← CLOSED", "#d78b83")}
    common=(plates,visions,timing,shadow,stamps,bubbles,panels)
    if args.still is not None:
        compose(args.still,*common).save(args.out)
        return
    start=args.from_frame
    command=["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-an","-vf",
             f"settb=1/24,setpts=PTS+{start},ass=../street_walk/lyrics.ass,setpts=PTS-STARTPTS",
             "-c:v","libx264","-threads","2","-preset","veryfast","-crf","18",
             "-pix_fmt","yuv420p","-movflags","+faststart",str(args.out.resolve())]
    with subprocess.Popen(command,stdin=subprocess.PIPE,cwd=ROOT) as enc:
        for index in range(start,args.to_frame):
            enc.stdin.write(compose(index/FPS,*common).tobytes())
            if (index-start)%240==0:
                print(f"Rendered {index/FPS:.2f}s",flush=True)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg export failed")


if __name__=="__main__":
    main()
