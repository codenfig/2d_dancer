"""Composite the dancer over textured backgrounds and burn in the lyric track."""
import argparse
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from render import CHANGES, FPS, H, SCENES, TAU, W, analyze, dancer

SCENE_POSITIONS = [(696, 574), (644, 580), (664, 600), (672, 584)]


def backdrops():
    with Image.open(HERE / "backgrounds.png") as sheet:
        sheet = sheet.convert("RGB")
        center_x, center_y = sheet.width // 2, sheet.height // 2
        boxes = [(0, 0, center_x-2, center_y-2), (center_x+2, 0, sheet.width, center_y-2),
                 (0, center_y+2, center_x-2, sheet.height), (center_x+2, center_y+2, sheet.width, sheet.height)]
        return [ImageOps.fit(sheet.crop(box), (W+56, H+32), Image.Resampling.LANCZOS) for box in boxes]


def shadow():
    sprite = Image.new("RGBA", (260, 60))
    draw = ImageDraw.Draw(sprite)
    draw.ellipse((15, 15, 244, 44), fill=(30, 17, 31, 120))
    draw.ellipse((53, 22, 203, 37), fill=(27, 16, 25, 160))
    return sprite.filter(ImageFilter.GaussianBlur(7))


def font(size):
    for family in ("LiberationSerif-Italic.ttf", "Times New Roman Italic.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def title_plate():
    overlay = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle((55, 155, 603, 336), radius=12, fill=(28, 16, 37, 166))
    for text, y in (("Tomorrow in a",165), ("Dressing Gown",235)):
        d.text((84, y), text, font=font(76), fill=(255, 234, 213, 255), stroke_width=1,
               stroke_fill=(41, 26, 43, 255))
    d.line((89, 318, 240, 318), fill=(233, 157, 143, 255), width=2)
    return overlay


def frame(t, duration, beat, offset, rms, scenes, ground_shadow, title):
    part = next(i for i in range(len(SCENES)) if t / duration < CHANGES[i+1])
    scene = SCENES[part]
    fraction = (t/duration-CHANGES[part])/(CHANGES[part+1]-CHANGES[part])
    pan = round(28+27*math.sin(fraction*2.4+part*.9))
    tilt = round(16+13*math.cos(fraction*2.0+part))
    bg = scenes[scene].crop((pan,tilt,pan+W,tilt+H))
    phase = (t-offset)*TAU/(2*beat)
    energy = min(1., .39 + .5*float(rms[min(len(rms)-1, int(t*100))]))
    base_x, base_y = SCENE_POSITIONS[scene]
    x = base_x + (55 if part == 0 else 115)*math.sin(fraction*4+part*.7) - (pan-28)*.6
    if part == 0:
        x += 123
    floor = base_y - (tilt-16)*.4
    scale = (1.23,1.17,1.05,1.21)[scene] + .09*math.sin(fraction*math.pi)
    y = floor - 146*scale

    actor = Image.new("RGBA",(390,510))
    anchor_x, anchor_y = 195, 265
    dancer(ImageDraw.Draw(actor),anchor_x,anchor_y,scale,phase,energy,t,scene,draw_shadow=False)
    actor_x, actor_y = round(x-anchor_x), round(y-anchor_y)
    bg.paste(ground_shadow,(round(x-ground_shadow.width/2),round(floor-20)),ground_shadow)
    bg.paste(actor,(actor_x,actor_y),actor)
    if t < 8.5:
        opacity = min(1., t/1.0, (8.5-t)/1.2)
        plate = title.copy()
        plate.putalpha(title.getchannel("A").point(lambda v: round(v*opacity)))
        bg.paste(plate,(0,0),plate)
    if duration-t < 2.6:
        bg = Image.blend(bg,Image.new("RGB",bg.size,"#1c1229"),1-(duration-t)/2.6)
    return bg


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE/"Tomorrow_in_a_Dressing_Gown_Realistic_Lyrics.mp4")
    parser.add_argument("--still",type=float)
    parser.add_argument("--clean",action="store_true",help="Render without the lyric overlay")
    args=parser.parse_args()
    song=HERE.parent/"song.mp3"
    duration,beat,offset,rms=analyze(song)
    scenes=backdrops()
    title=title_plate()
    shade=shadow()
    if args.still is not None:
        frame(args.still,duration,beat,offset,rms,scenes,shade,title).save(args.output)
        return
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(song),"-map","0:v:0","-map","1:a:0"]
    if not args.clean:
        command.extend(["-vf","ass=lyrics.ass"])
    command += ["-c:v","libx264","-threads","4","-preset","fast","-crf","19","-pix_fmt","yuv420p",
                "-c:a","aac","-b:a","256k","-movflags","+faststart",str(args.output.resolve())]
    with subprocess.Popen(command,stdin=subprocess.PIPE,cwd=HERE) as encoder:
        assert encoder.stdin is not None
        for index in range(math.ceil(duration*FPS)):
            encoder.stdin.write(frame(index/FPS,duration,beat,offset,rms,scenes,shade,title).tobytes())
            if index % (FPS*20)==0:
                print(f"Rendered {index/FPS:.0f}/{duration:.0f}s",flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg encoding failed")


if __name__=="__main__":
    main()
