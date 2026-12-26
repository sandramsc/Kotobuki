"""Render a 1600×900 celestial 2027 campaign snapshot without member names."""
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import hashlib
import random

SIZE=(1600,900)
GOLD=(235,201,141)


def font(size, serif=False, bold=False):
    family = 'DejaVuSerif' if serif else 'DejaVuSans'
    filename = family + ('-Bold' if bold else '') + '.ttf'
    mac = ('Georgia' if serif else 'Arial') + (' Bold' if bold else '') + '.ttf'
    candidates = [Path(__file__).parent/'assets'/filename,
                  Path('/System/Library/Fonts/Supplemental')/mac,
                  filename]
    for path in candidates:
        try:
            return ImageFont.truetype(str(path),size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def year_mask():
    """Use the same bold serif numeral silhouette as the web convergence."""
    mask=Image.new('L',SIZE)
    d=ImageDraw.Draw(mask)
    for size in range(430,79,-10):
        f=font(size,True,True)
        left,top,right,bottom=d.textbbox((0,0),'2027',font=f)
        if right-left<=1200 and bottom-top<=365:
            break
    x=800-(right-left)/2-left
    y=423-(bottom-top)/2-top
    d.text((round(x),round(y)),'2027',font=f,fill=255)
    return mask


def celestial_year(img,stars):
    mask=year_mask()
    # Soft light within the outline, not a second set of member stars.
    halo=mask.filter(ImageFilter.GaussianBlur(23)).point(lambda v:round(v*.13))
    img=Image.composite(Image.new('RGB',SIZE,(89,94,129)),img,halo)
    pixels=mask.load()
    points=[(x,y) for y in range(205,641,6) for x in range(175,1426,6) if pixels[x,y]>175]
    if not points:
        return img
    random.Random(2027).shuffle(points)
    glows=Image.new('RGB',SIZE);gd=ImageDraw.Draw(glows)
    core=Image.new('RGBA',SIZE);d=ImageDraw.Draw(core)
    # One luminous point per real eligible member. Star keys never appear as text.
    for index,(key,awakened) in enumerate(stars):
        r=random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:16],16))
        x,y=points[index%len(points)]
        x+=r.uniform(-2,2);y+=r.uniform(-2,2)
        bright=bool(awakened) or r.random()<.055
        warm=bool(awakened) or r.random()<.44
        size=1.0+r.random()**2*1.6+(1.1 if bright else 0)
        color=(255,220,155) if warm else (202,221,255)
        if bright:
            color=(255,241,192) if warm else (233,244,255)
        glow=5.0+size*1.4
        gd.ellipse((x-glow,y-glow,x+glow,y+glow),fill=(83,61,33) if warm else (48,76,122))
        d.ellipse((x-size,y-size,x+size,y+size),fill=(*color,255))
        if bright and r.random()<.28:
            length=size*2.35
            d.line((x-length,y,x+length,y),fill=(*color,160),width=1)
            d.line((x,y-length,x,y+length),fill=(*color,160),width=1)
            d.ellipse((x-.9,y-.9,x+.9,y+.9),fill=(255,255,255,255))
    img=ImageChops.screen(img,glows.filter(ImageFilter.GaussianBlur(7)))
    return Image.alpha_composite(img.convert('RGBA'),core).convert('RGB')


def snapshot(stars,stats,phase,day,preview=False):
    img=Image.new('RGB',SIZE,'#060914')
    glow=Image.new('RGB',SIZE,'#060914');g=ImageDraw.Draw(glow)
    g.ellipse((255,160,1345,705),fill='#18253e')
    g.ellipse((490,260,1110,590),fill='#332d35')
    glow=glow.filter(ImageFilter.GaussianBlur(120));img=Image.blend(img,glow,.75);d=ImageDraw.Draw(img)
    rng=random.Random(2027)
    # Decorative distant dust is subdued and visually distinct from members.
    for _ in range(430):
        x,y=rng.uniform(40,1560),rng.uniform(40,860)
        shade=rng.randrange(35,91)
        d.ellipse((x,y,x+1,y+1),fill=(shade,shade+12,shade+33))
    img=celestial_year(img,stars)
    d=ImageDraw.Draw(img)
    d.rectangle((35,35,1565,865),outline='#76664c',width=1)
    def text(line,y,f,fill):
        d.text((800,y),line,font=f,anchor='mm',fill=fill)
    text('B L A C K   P Y T H O N   D E V S',79,font(18),GOLD)
    text('The Sky We Share',145,font(53,True),'#f3e5c7')
    text('Every light belongs to this sky.' if phase=='gathering' else 'Happy New Year, Black Python Devs.',699,font(36,True),'#f3e5c7')
    text(f"{stats['stars']:,} stars   ·   {stats['awakened']:,} awakened   ·   {stats['encounters']:,} encounters   ·   {stats['connections']:,} connections",
         759,font(23),'#c9d0df')
   
    output=BytesIO();img.save(output,'PNG');return output.getvalue()
