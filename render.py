"""Render an original 2D music video from the supplied recording."""
import argparse
import math
import random
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
TAU = 2 * math.pi
INK = "#30203e"
SKIN = "#b96f57"
LIGHT = "#e09b75"
ROBE = "#a55492"
CUFF = "#e6abc6"
CREAM = "#ffead4"
ROOT = Path(__file__).resolve().parent


def font(size, serif=False):
    names = (["LiberationSerif-Italic.ttf", "Times New Roman Italic.ttf"]
             if serif else ["DejaVuSans.ttf", "Arial.ttf"])
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


TITLE, SMALL = font(82, True), font(19)
GRADIENTS = [
    ((49, 30, 71), (150, 85, 113)),
    ((82, 50, 101), (247, 164, 135)),
    ((47, 47, 82), (223, 132, 127)),
    ((54, 46, 98), (252, 177, 136)),
]


def make_background(scene):
    top, bottom = map(np.array, GRADIENTS[scene])
    ramp = np.linspace(0, 1, H)[:, None, None]
    rng = np.random.default_rng(65 + scene)
    grain = rng.normal(0, 1.35, (H, W, 1))
    bg = Image.fromarray(np.clip(top + ramp * (bottom - top) + grain, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(bg)
    rand = random.Random(103 + scene)
    if scene in (0, 2):
        ground = 560 if scene == 0 else 550
        d.rectangle((0, ground, W, H), fill="#49314f" if scene == 0 else "#4a3453")
        for x in range(-520, 1650, 115):
            d.line((W // 2 + (x - W // 2) * .55, ground, x, H), fill="#5f435e", width=2)
        for y in (574, 601, 637, 688):
            d.line((0, y, W, y), fill="#553953", width=2)
        if scene == 0:
            d.rounded_rectangle((175, 87, 550, 435), 24, fill="#281d41")
            d.rounded_rectangle((192, 105, 533, 416), 14, fill="#71558f")
            d.ellipse((398, 145, 480, 227), fill="#ffcfad")
            for _ in range(33):
                x, y = rand.randint(215, 506), rand.randint(123, 309)
                d.ellipse((x, y, x + 2, y + 2), fill="#debfdd")
            d.polygon([(193, 350), (278, 286), (336, 334), (424, 269), (532, 351), (532, 416), (193, 416)], fill="#51436f")
            d.rectangle((353, 107, 367, 416), fill="#332342")
            d.rectangle((192, 252, 533, 263), fill="#332342")
            d.polygon([(128, 95), (213, 95), (204, 204), (181, 342), (114, 361), (145, 230)], fill="#cb819c")
            d.polygon([(514, 94), (603, 94), (582, 204), (620, 374), (540, 350), (523, 226)], fill="#cb819c")
            d.rounded_rectangle((895, 390, 1180, 553), 25, fill="#342640")
            d.rounded_rectangle((879, 458, 1196, 554), 23, fill="#88627a")
            d.rounded_rectangle((899, 443, 984, 492), 13, fill="#cf969c")
            d.rounded_rectangle((974, 463, 1196, 543), 14, fill="#a85081")
            for x in (1050, 1102, 1154):
                d.line((x, 469, x, 530), fill="#bd6998", width=3)
            d.ellipse((360, 571, 930, 694), fill="#80506e", outline="#bc7b98", width=4)
        else:
            d.rectangle((75, 326, 404, 546), fill="#544065")
            for x in (90, 194, 298):
                d.rounded_rectangle((x, 351, x+92, 527), 6, fill="#65507a", outline="#9e7292", width=3)
                d.ellipse((x+72, 424, x+81, 433), fill="#f8caa2")
            d.rounded_rectangle((63, 312, 417, 338), 7, fill="#f2bbac")
            d.rounded_rectangle((125, 269, 183, 313), 9, fill="#d78279")
            d.ellipse((173, 277, 196, 300), outline="#d78279", width=5)
            d.line((109, 172, 382, 172), fill="#f9c0ae", width=9)
            for x in (140, 220, 304):
                d.arc((x, 176, x+46, 248), 10, 347, fill="#d8a6b1", width=5)
            d.rounded_rectangle((879, 93, 1142, 357), 13, fill="#402c52")
            d.rectangle((895, 111, 1126, 342), fill="#e3a7a6")
            d.ellipse((1018, 151, 1080, 213), fill="#ffdcac")
            d.polygon([(895, 290), (970, 235), (1050, 279), (1126, 234), (1126, 342), (895, 342)], fill="#896589")
            d.line((1010, 111, 1010, 342), fill="#59446d", width=9)
            d.line((896, 225, 1126, 225), fill="#59446d", width=9)
    else:
        sx, sy = (905, 193) if scene == 1 else (828, 224)
        for rad, c in [(115, "#b881a6"), (96, "#d99cae"), (76, "#ffcda8")]:
            d.ellipse((sx-rad, sy-rad, sx+rad, sy+rad), fill=c)
        for n, c in enumerate(("#a57a9d", "#82658e", "#695781")):
            pts = [(x, 393 + n * 34 + 34*math.cos(x/140 + n*2) + 15*math.sin(x/62+n))
                   for x in range(-20, W+45, 24)]
            d.polygon(pts + [(W,H),(0,H)], fill=c)
        for x in range(-48, W + 40, 75):
            y = 460 - rand.randrange(16, 155)
            width = rand.randrange(48, 91)
            c = rand.choice(("#554467", "#604767", "#735571"))
            if scene == 3 or x < 385 or x > 965:
                d.rectangle((x, y, x+width, 535), fill=c)
                d.polygon([(x-6,y),(x+width//2,y-30),(x+width+5,y)], fill="#4b3a59")
                for wx in range(x+11,x+width-8,18):
                    for wy in range(y+17, 511, 26):
                        if rand.random() < .58:
                            d.rectangle((wx,wy,wx+7,wy+10), fill=rand.choice(("#e8ae8c","#be8a94","#f6c68d")))
        if scene == 3:
            d.rectangle((0, 529, W, H), fill="#4b3757")
            d.line((0, 536, W, 536), fill="#a6738a", width=7)
            for x in range(-140, W+150, 105):
                d.line((W/2+(x-W/2)*.35, 549, x, H), fill="#644663", width=2)
        else:
            d.polygon([(0,522),(452,478),(829,478),(W,514),(W,H),(0,H)], fill="#94718e")
            d.polygon([(551,480),(738,480),(1102,H),(139,H)], fill="#b78b99")
            for x in (112, 294, 998, 1162):
                d.line((x, 399, x, 598), fill="#3c2d4d", width=7)
                d.ellipse((x-13, 377, x+13, 407), fill="#ffd4ae")
    d.rectangle((0, 0, W-1, H-1), outline="#493457", width=2)
    return bg


def point(x, y, length, angle):
    return x + math.sin(angle) * length, y + math.cos(angle) * length


def stroke(d, points, fill, width):
    width = round(width)
    d.line(points, fill=fill, width=width, joint="curve")
    r = width / 2
    for x, y in points:
        d.ellipse((x-r, y-r, x+r, y+r), fill=fill)


def dancer(d, x, y, scale, phase, energy, t, scene, draw_shadow=True):
    pulse = math.sin(phase)
    sway = math.sin(phase / 2)
    turn = math.sin(phase / 4 + scene)
    bob = 8 * math.cos(phase * 2) * energy + 4 * pulse
    lean = 13 * sway * energy
    face = turn * 8
    def p(a, b):
        return round(x + a*scale), round(y + (b+bob)*scale)
    def poly(coords, fill, edge=None, width=3):
        pts = [p(*pt) for pt in coords]
        d.polygon(pts, fill=fill)
        if edge:
            d.line(pts+[pts[0]], fill=edge, width=max(1,round(scale*width)), joint="curve")
    def line(coords, fill, width=3):
        stroke(d, [p(*pt) for pt in coords], fill, max(1,scale*width))
    def oval(a,b,c,e,fill,edge=None,width=2):
        d.ellipse((*p(a,b),*p(c,e)), fill=fill, outline=edge, width=max(1,round(scale*width)))

    if draw_shadow:
        d.ellipse((x-96*scale,y+141*scale,x+100*scale,y+163*scale), fill="#523d61")
    hip = (lean*.4, 29)
    shoulder = (lean, -84)
    # Feet and knees trace opposing paths so the weight visibly changes sides.
    for side in (-1, 1):
        fx = side*35 + side*32*pulse*energy
        fy = 143 - max(0, side*math.sin(phase + .45))*27*energy - bob
        knee = ((hip[0]+fx)/2 + side*12, 89+max(0,side*pulse)*5)
        leg = [(hip[0]+side*14, hip[1]), knee, (fx, fy-6)]
        line(leg, INK, 18)
        line(leg, "#d9949c" if side == 1 else "#a6688c", 12)
        oval(fx-17,fy-11,fx+21,fy+4,"#f2a6b7",INK,3)
        line([(fx-11,fy+2),(fx+17,fy+3)],"#9a597c",2)
    # The sleeves follow the shoulders, with separate elbow and wrist arcs.
    for side in (-1, 1):
        spread = .62 + .91 * (.5 + .5 * math.sin(phase+side*1.4)) * energy
        elbow = point(shoulder[0]+side*29, -70, 50, side*spread)
        wrist = point(*elbow, 43, side*(spread+.20+energy*.8*math.sin(phase-.8)*side))
        arm = [(shoulder[0]+side*29,-70), elbow, wrist]
        line(arm, INK, 29)
        line(arm, "#8b467e" if side == -1 else ROBE, 24)
        cuff = point(*elbow, 34, side*(spread+.20+energy*.8*math.sin(phase-.8)*side))
        line([cuff,wrist], CUFF, 15)
        oval(wrist[0]-9,wrist[1]-8,wrist[0]+10,wrist[1]+11,LIGHT,INK,2)
    hem = 77 + 10*pulse*energy
    skirt = sway*24*energy
    poly([(lean-32,-86),(lean-17,-96),(lean+18,-96),(lean+36,-84),
          (hip[0]+30,6),(skirt+58,hem-2),(skirt+30,hem+11),(skirt-30,hem+14),
          (skirt-57,hem+3),(hip[0]-29,9)], ROBE, INK, 4)
    poly([(lean-25,-91),(lean+12,-93),(hip[0]+21,-17),(skirt+36,hem+8),
          (skirt-3,hem+14),(hip[0]-12,-20)], "#bd72a5")
    line([(lean-32,-87),(lean-11,-51),(hip[0]+17,-19),(skirt+29,hem+8)],CUFF,7)
    line([(lean+24,-91),(lean+12,-70),(lean-.5,-59)],"#f0bed3",5)
    line([(hip[0]-31,-15),(hip[0]+31,-12)],"#703963",10)
    line([(hip[0]-30,-16),(hip[0]+31,-14)],"#e2a1bd",6)
    line([(hip[0]+13,-13),(hip[0]+32,-2),(skirt+44,25)],CUFF,6)
    line([(hip[0]+13,-13),(hip[0]+7,10),(hip[0]+23,29)],CUFF,6)
    for i in range(7):
        a = skirt-41 + i*13
        b = hem + 2 - abs(i-3)
        oval(a,b,a+3,b+3,"#f4c5d6")
    # Head, swept curls, eyes and an open/closed singing mouth.
    hx = lean + face
    oval(hx-44,-171,hx+40,-76,INK)
    oval(hx-12,-103,hx+14,-81,SKIN,INK,2)
    oval(hx-40,-130,hx-23,-110,SKIN,INK,2)
    oval(hx+23,-130,hx+40,-111,SKIN,INK,2)
    oval(hx-33,-159,hx+34,-98,LIGHT,INK,3)
    poly([(hx-32,-137),(hx-42,-149),(hx-35,-172),(hx-15,-182),(hx+21,-176),
          (hx+38,-160),(hx+34,-133),(hx+19,-145),(hx+1,-151),(hx-16,-141)],
         "#3c2647", INK)
    for a,b,r in [(-26,-164,16),(-7,-174,17),(13,-175,17),(29,-164,15)]:
        oval(hx+a-r,b-r,hx+a+r,b+r,"#4f304f")
    line([(hx-33,-163),(hx-12,-177),(hx+17,-173)],"#794b6b",3)
    oval(hx-35,-172,hx-25,-161,"#ffcf93")
    oval(hx-30,-175,hx-20,-165,"#f6a9b0")
    blink = t % 4.07 < .11
    for a in (-15, 15):
        eyeline = hx+a+turn*3
        if blink:
            line([(eyeline-5,-130),(eyeline+5,-130)],INK,2)
        else:
            oval(eyeline-5,-135,eyeline+5,-124,"#fff1da")
            oval(eyeline-2+turn,-134,eyeline+4+turn,-124,INK)
            oval(eyeline,-133,eyeline+2,-131,"#ffffff")
        line([(eyeline-6,-139),(eyeline+4,-140)],"#674051",2)
    oval(hx-25,-123,hx-15,-117,"#d97c73")
    oval(hx+18,-123,hx+27,-117,"#d97c73")
    mouth = 3+10*abs(math.sin(phase*.75+math.sin(t*2.1))) * energy
    oval(hx-8,-118,hx+11,-118+mouth,"#62304c",INK,1.5)
    if mouth > 7:
        oval(hx-3,-114+mouth/2,hx+6,-108+mouth/2,"#e7919d")


def analyze(song):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(song), "-f", "f32le",
        "-ac", "1", "-ar", "12000", "pipe:1"])
    samples = np.frombuffer(raw, dtype="<f4")
    hop = 120
    blocks = np.lib.stride_tricks.sliding_window_view(samples, 480)[::hop]
    spectrum = np.abs(np.fft.rfft(blocks*np.hanning(480), axis=1))
    bands = np.log1p(spectrum[:, 2:80])
    flux = np.maximum(0, np.diff(bands, axis=0, prepend=bands[:1])).mean(axis=1)
    ac = np.correlate(flux[:7500] - flux[:7500].mean(), flux[:7500] - flux[:7500].mean(), "full")[7499:]
    options = np.arange(33, 77)
    lag = options[np.argmax(ac[options] + .3*ac[options*2])]
    grid = np.floor(np.arange(len(flux)) % lag).astype(int)
    offset = np.argmax(np.bincount(grid, weights=flux, minlength=lag)) / 100
    level = np.sqrt((blocks * blocks).mean(axis=1))
    return len(samples)/12000, lag/100, offset, level / max(.001,np.percentile(level,90))


SCENES = [0, 0, 1, 2, 2, 3, 1, 3, 3]
CHANGES = [0, .09, .22, .36, .48, .59, .71, .81, .93, 1.01]


def compose(t, duration, period, offset, rms, backgrounds):
    part = next(i for i in range(len(SCENES)) if t / duration < CHANGES[i+1])
    scene = SCENES[part]
    u = (t/duration-CHANGES[part])/(CHANGES[part+1]-CHANGES[part])
    img = backgrounds[scene].copy()
    d = ImageDraw.Draw(img)
    phase = (t-offset)*TAU / (2*period)
    energy = min(1.0, .40 + .48*float(rms[min(len(rms)-1, round(t*100))]))
    if part == 0:
        x = 724 + 31*math.sin(phase/3)
    else:
        x = 640 + (150 if scene == 1 else 108)*math.sin(u*math.pi*1.35+part*.87)
    y = 417 if scene != 3 else 399
    scale = (1.18,1.31,1.13,1.22)[scene] + (0.11 if part in (1,5,8) else 0)
    for i in range(11):
        angle = i*2.4+phase*.09
        radius = 136+(i*59)%214
        px = x+math.cos(angle)*radius
        py = y-75+math.sin(angle)*radius*.64
        size = max(1.5, 6*abs(math.sin(phase*.16+i*1.1)))
        if (i+part)%3 == 0:
            d.polygon([(px-size,py),(px,py-size*1.7),(px+size,py),(px,py+size*1.7)],fill="#ffd5a8")
        else:
            d.ellipse((px-size/2,py-size/2,px+size/2,py+size/2),fill="#e4adba")
    dancer(d, x, y, scale, phase, energy, t, scene)
    if t < 9:
        a = min(1, t/1.1, (9-t)/1.6)
        layer = Image.new("RGBA", img.size)
        title = ImageDraw.Draw(layer)
        fg = (255,233,210,round(255*a))
        title.text((67,110), "Tomorrow in a", font=TITLE, fill=fg)
        title.text((67,181), "Dressing Gown", font=TITLE, fill=fg)
        title.line((74, 283, 222, 283), fill=(250,180,166,round(a*255)), width=2)
        title.text((74,302), "A N   A N I M A T E D   M U S I C   V I D E O",font=SMALL,fill=fg)
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    if part > 0:
        edge = t-duration*CHANGES[part]
        if edge < .28:
            img = Image.blend(img, Image.new("RGB",img.size,"#f2b4b4"), .19*(1-edge/.28))
    if duration-t < 2.4:
        img = Image.blend(img, Image.new("RGB", img.size, "#261b37"),1-(duration-t)/2.4)
    return img


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--song",type=Path,default=ROOT/"song.mp3")
    parser.add_argument("--output",type=Path,default=ROOT/"Tomorrow_in_a_Dressing_Gown.mp4")
    parser.add_argument("--still",type=float,help="Render a PNG at this song timestamp")
    args = parser.parse_args()
    duration, beat, offset, rms = analyze(args.song)
    print(f"{duration:.2f} seconds, estimated tempo {60/beat:.1f} BPM",flush=True)
    backgrounds = [make_background(i) for i in range(4)]
    if args.still is not None:
        compose(args.still,duration,beat,offset,rms,backgrounds).save(args.output)
        return
    command = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
               "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(args.song),"-map","0:v:0","-map","1:a:0",
               "-c:v","libx264","-threads","4","-preset","fast","-crf","19","-pix_fmt","yuv420p",
               "-c:a","aac","-b:a","256k","-movflags","+faststart","-shortest",str(args.output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        assert encoder.stdin is not None
        for f in range(math.ceil(duration*FPS)):
            encoder.stdin.write(compose(f/FPS,duration,beat,offset,rms,backgrounds).tobytes())
            if f % (FPS*20) == 0:
                print(f"Rendered {f/FPS:.0f}/{duration:.0f}s",flush=True)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("FFmpeg export failed")


if __name__ == "__main__":
    main()
