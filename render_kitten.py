#!/usr/bin/env python3
"""Draw a warm, hand-built kitten scene for the make.fun entry."""

import hashlib
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

SIZE, SCALE = 1024, 2
HI = SIZE * SCALE
RNG = random.Random(4172026)


def p(value):
    return round(value * SCALE)


def ellipse(draw, bounds, fill, outline=None, width=1):
    draw.ellipse(tuple(p(value) for value in bounds), fill=fill, outline=outline, width=p(width))


def line(draw, points, fill, width=1):
    draw.line([(p(x), p(y)) for x, y in points], fill=fill, width=p(width), joint="curve")


def polygon(draw, points, fill):
    draw.polygon([(p(x), p(y)) for x, y in points], fill=fill)


def blend(a, b, amount):
    return tuple(round(x * (1 - amount) + y * amount) for x, y in zip(a, b))


def gradient(draw, bounds, inner, outer, steps=48):
    left, top, right, bottom = bounds
    for index in range(steps, -1, -1):
        amount = index / steps
        dx, dy = (right-left)*amount/2, (bottom-top)*amount/2
        ellipse(draw, (left+dx, top+dy, right-dx, bottom-dy), blend(inner, outer, amount))


def curve(start, control_a, control_b, end, count=24):
    points = []
    for index in range(count+1):
        t, u = index/count, 1-index/count
        points.append((u**3*start[0]+3*u*u*t*control_a[0]+3*u*t*t*control_b[0]+t**3*end[0],
                       u**3*start[1]+3*u*u*t*control_a[1]+3*u*t*t*control_b[1]+t**3*end[1]))
    return points


def background():
    image = Image.new("RGBA", (HI, HI), (250, 240, 220, 255))
    draw = ImageDraw.Draw(image)
    for y in range(HI):
        color = blend((255,249,233), (231,205,164), y/(HI-1)*0.48)
        draw.line((0,y,HI,y), fill=color+(255,))
    glow = Image.new("RGBA", image.size, (0,0,0,0))
    gd = ImageDraw.Draw(glow)
    for i in range(45,-1,-1):
        t = i/45
        bounds = (70+650*t, 25+540*t, 480-650*t, 420-540*t)
        if bounds[2] > bounds[0] and bounds[3] > bounds[1]:
            ellipse(gd, bounds, (255,222,153,round(3+22*(1-t))))
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(p(62))))
    bokeh = Image.new("RGBA", image.size, (0,0,0,0))
    bd = ImageDraw.Draw(bokeh)
    for x,y,r,a in [(163,190,25,42),(842,245,18,36),(770,126,11,30),(244,350,10,28),(890,442,28,24)]:
        ellipse(bd,(x-r,y-r,x+r,y+r),(255,252,237,a))
    image.alpha_composite(bokeh.filter(ImageFilter.GaussianBlur(p(12))))
    return image


def fur_layer(bounds, count, base, center_y):
    marks = Image.new("RGBA", (HI,HI), (0,0,0,0))
    draw = ImageDraw.Draw(marks)
    left,top,right,bottom = bounds
    for _ in range(count):
        x,y = RNG.uniform(left+9,right-9), RNG.uniform(top+9,bottom-9)
        angle = math.atan2(y-center_y,x-510)*0.35 + math.pi/2 + RNG.uniform(-0.42,0.42)
        length = RNG.uniform(7,17)
        if RNG.random() < 0.48:
            tint = blend((226,164,101),(255,243,215),RNG.random())
        else:
            tint = blend(base,(255,250,233),RNG.uniform(0.15,0.8))
        color = tint+(RNG.randint(34,76),)
        line(draw,[(x,y),(x+math.cos(angle)*length,y+math.sin(angle)*length)],color,RNG.uniform(0.75,1.3))
    mask = Image.new("L",(HI,HI),0)
    ellipse(ImageDraw.Draw(mask),bounds,255)
    marks.putalpha(Image.composite(marks.getchannel("A"),Image.new("L",(HI,HI),0),mask))
    return marks


def draw_kitten(image):
    body = Image.new("RGBA",image.size,(0,0,0,0))
    gradient(ImageDraw.Draw(body),(318,455,708,834),(255,244,218),(202,151,99),60)
    image.alpha_composite(body)
    image.alpha_composite(fur_layer((318,455,708,834),2200,(240,213,172),630))
    chest = Image.new("RGBA",image.size,(0,0,0,0))
    gradient(ImageDraw.Draw(chest),(424,540,611,802),(255,251,230),(239,220,186),38)
    image.alpha_composite(chest)
    image.alpha_composite(fur_layer((424,540,611,802),400,(251,238,212),680))

    head = Image.new("RGBA",(p(500),p(500)),(0,0,0,0))
    d = ImageDraw.Draw(head)
    polygon(d,[(82,185),(60,20),(200,119),(229,194)],(231,163,95,255))
    polygon(d,[(296,194),(326,119),(445,20),(423,185)],(228,158,90,255))
    polygon(d,[(99,153),(86,48),(181,124)],(222,133,135,255))
    polygon(d,[(334,124),(422,48),(407,153)],(222,133,135,255))
    ellipse(d,(69,108,220,260),(247,229,198,255))
    ellipse(d,(296,108,436,260),(247,229,198,255))
    gradient(d,(42,104,458,476),(255,249,226),(229,192,145),60)
    ellipse(d,(66,94,254,245),(236,173,103,255))
    ellipse(d,(246,82,420,208),(232,164,93,255))
    ellipse(d,(59,153,215,245),(251,224,183,255))
    ellipse(d,(285,146,434,243),(250,225,186,255))
    ellipse(d,(115,153,241,232),(255,245,219,255))
    ellipse(d,(261,140,374,226),(255,245,219,255))
    face_fur=Image.new("RGBA",head.size,(0,0,0,0))
    fur_draw=ImageDraw.Draw(face_fur)
    for _ in range(850):
        x,y=RNG.uniform(55,445),RNG.uniform(135,455)
        tint=blend((255,247,223),(201,139,76),RNG.random())+(RNG.randint(27,59),)
        line(fur_draw,[(x,y),(x+RNG.uniform(-2,2),y+RNG.uniform(5,12))],tint,RNG.uniform(0.65,1.05))
    face_mask=Image.new("L",head.size,0)
    face_mask_draw=ImageDraw.Draw(face_mask)
    ellipse(face_mask_draw,(42,104,458,476),255)
    polygon(face_mask_draw,[(82,185),(60,20),(200,119),(229,194)],255)
    polygon(face_mask_draw,[(296,194),(326,119),(445,20),(423,185)],255)
    face_fur.putalpha(Image.composite(face_fur.getchannel("A"),Image.new("L",head.size,0),face_mask))
    head.alpha_composite(face_fur)
    for cx,cy in [(165,283),(337,283)]:
        d = ImageDraw.Draw(head)
        ellipse(d,(cx-49,cy-56,cx+49,cy+61),(113,71,46,255))
        ellipse(d,(cx-43,cy-50,cx+43,cy+55),(255,250,232,255))
        ellipse(d,(cx-37,cy-42,cx+37,cy+47),(190,115,43,255))
        for radius in range(36,4,-2):
            t = (1-radius/38)*0.78
            ellipse(d,(cx-radius,cy-radius-1,cx+radius,cy+radius+4),blend((239,178,72),(109,57,30),t)+(255,))
        ellipse(d,(cx-18,cy-31,cx+18,cy+39),(48,35,29,255))
        ellipse(d,(cx-29,cy-38,cx-8,cy-17),(255,255,247,255))
        ellipse(d,(cx+12,cy+14,cx+22,cy+24),(255,239,198,240))
        ellipse(d,(cx-50,cy-57,cx+50,cy+62),None,(103,67,49,245),2.3)
    d = ImageDraw.Draw(head)
    ellipse(d,(91,346,173,398),(245,175,154,80))
    ellipse(d,(327,346,409,398),(245,175,154,80))
    polygon(d,[(232,359),(250,348),(268,359),(250,377)],(212,119,117,255))
    ellipse(d,(239,354,251,366),(229,145,138,255))
    ellipse(d,(250,354,262,366),(229,145,138,255))
    line(d,[(250,374),(250,392)],(121,78,67,220),2)
    line(d,curve((250,391),(236,410),(222,410),(211,398),12),(121,78,67,210),2)
    line(d,curve((250,391),(264,410),(278,410),(289,398),12),(121,78,67,210),2)
    for side in (-1,1):
        for i in range(3):
            start=(250+side*54,372+i*7)
            end=(250+side*(145+i*6),354+i*25)
            line(d,curve(start,(250+side*90,356+i*8),(250+side*124,361+i*20),end,18),(126,94,75,120),1)
    image.alpha_composite(head.rotate(-9,resample=Image.Resampling.BICUBIC),(p(262),p(204)))


def draw_basket(image):
    d=ImageDraw.Draw(image)
    polygon(d,[(257,775),(765,775),(718,917),(305,917)],(171,111,63,255))
    for row in range(8):
        y=804+row*15
        color=(202+(row%2)*12,145+(row%2)*9,87+(row%2)*4,255)
        line(d,curve((262,y),(365,y+16),(647,y+16),(759,y)),color,8)
        for col in range(12):
            x=282+col*41+(row%2)*17
            ellipse(d,(x-4,y-4,x+4,y+4),(135,85,48,230))
    line(d,curve((252,780),(365,733),(655,733),(772,780),35),(229,178,116,255),16)
    line(d,curve((252,787),(365,744),(655,744),(772,787),35),(150,94,52,255),4)
    line(d,curve((302,916),(423,945),(610,945),(720,916)),(233,185,125,255),7)


def draw_yarn(image):
    d=ImageDraw.Draw(image)
    line(d,curve((584,762),(630,752),(651,752),(666,767)),(128,82,73,90),7)
    gradient(d,(621,706,744,829),(245,183,177),(152,91,98),44)
    for offset in (-34,-16,2,20,38):
        line(d,curve((681+offset,718),(633+offset,742),(720+offset,791),(680+offset,818)),(255,214,203,155),2)
    line(d,curve((689,816),(735,858),(574,861),(553,913),30),(165,103,104,230),4)
    ellipse(d,(654,724,671,741),(255,226,215,205))


def draw_reaching_paw(image):
    shadow=Image.new("RGBA",image.size,(0,0,0,0))
    ellipse(ImageDraw.Draw(shadow),(569,666,690,758),(116,77,51,78))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(p(7))))
    paw=Image.new("RGBA",image.size,(0,0,0,0))
    paw_draw=ImageDraw.Draw(paw)
    ellipse(paw_draw,(574,665,683,750),(219,177,130,255))
    gradient(paw_draw,(578,663,679,746),(255,251,232),(228,196,157),34)
    for bounds in [(581,650,611,704),(606,643,638,703),(633,651,662,706)]:
        gradient(paw_draw,bounds,(255,253,238),(235,207,173),20)
    ellipse(paw_draw,(578,663,679,746),None,(224,198,166,210),1.2)
    image.alpha_composite(paw)
    d=ImageDraw.Draw(image)
    line(d,[(608,694),(609,708)],(171,128,96,145),1.5)
    line(d,[(633,692),(634,707)],(171,128,96,145),1.5)


def render():
    image=background()
    draw_kitten(image)
    draw_basket(image)
    draw_yarn(image)
    draw_reaching_paw(image)
    grain=Image.effect_noise((SIZE,SIZE),7).convert("L").resize((HI,HI),Image.Resampling.BILINEAR)
    texture=Image.new("RGBA",image.size,(255,255,255,0))
    texture.putalpha(grain.point(lambda v:max(0,min(7,abs(v-128)//6))))
    image.alpha_composite(texture)
    return image.convert("RGB").resize((SIZE,SIZE),Image.Resampling.LANCZOS)


def main():
    output=Path(__file__).resolve().parent/"assets"/"kitten.png"
    output.parent.mkdir(parents=True,exist_ok=True)
    image=render()
    image.save(output,format="PNG",optimize=True)
    size=output.stat().st_size
    if size>1_048_576:
        raise SystemExit(f"PNG exceeds 1 MiB: {size} bytes")
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"{size} bytes, {image.width}x{image.height}, sha256 {digest}")


if __name__=="__main__":
    main()
