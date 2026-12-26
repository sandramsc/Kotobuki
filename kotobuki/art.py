"""Render a 1600×900 campaign snapshot; no member names appear in public artwork."""
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import hashlib
import math
import random

SIZE=(1600,900)
GOLD=(235,201,141)
def font(size, serif=False):
    candidates = [
        Path(__file__).parent/"assets"/("DejaVuSerif.ttf" if serif else "DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental")/("Georgia.ttf" if serif else "Arial.ttf"),
        "DejaVuSerif.ttf" if serif else "DejaVuSans.ttf"
    ]
    for path in candidates:
        try:return ImageFont.truetype(str(path),size)
        except OSError:pass
    return ImageFont.load_default(size=size)

def snapshot(stars, stats, phase, day, preview=False):
    img=Image.new("RGB",SIZE,"#060914")
    glow=Image.new("RGB",SIZE,"#060914");g=ImageDraw.Draw(glow)
    g.ellipse((340,165,1260,645),fill="#202b46");g.ellipse((630,300,970,520),fill="#59452d")
    glow=glow.filter(ImageFilter.GaussianBlur(105));img=Image.blend(img,glow,.75);d=ImageDraw.Draw(img)
    rng=random.Random(2027)
    for _ in range(430):
        x,y=rng.uniform(40,1560),rng.uniform(40,860)
        d.ellipse((x,y,x+1,y+1),fill=(83,105,145))
    for index,(key,awakened) in enumerate(stars):
        r=random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:16],16))
        radius=r.random()**.74; angle=index%5*math.tau/5+(r.random()-.5)*(.35+radius*.46)+radius*5.7
        x=800+math.cos(angle)*radius*550; y=410+math.sin(angle)*radius*270+(r.random()-.5)*65
        size=.6+r.random()**3*1.7+(1 if awakened else 0)
        color=GOLD if awakened or radius<.33 else (169,188,225)
        d.ellipse((x-size,y-size,x+size,y+size),fill=color)
    d.rectangle((35,35,1565,865),outline="#76664c",width=1)
    def text(line,y,f,fill): d.text((800,y),line,font=f,anchor="mm",fill=fill)
    text("B L A C K   P Y T H O N   D E V S",79,font(18),GOLD)
    text("A E T H E R",139,font(60,True),"#f3e5c7")
    text("The Sky We Share",189,font(24,True),GOLD)
    text("Every light belongs to this sky." if phase=="gathering" else "Happy New Year, Black Python Devs.",699,font(36,True),"#f3e5c7")
    text(f"{stats['stars']:,} stars   ·   {stats['awakened']:,} awakened   ·   {stats['encounters']:,} encounters   ·   {stats['connections']:,} connections",
         759,font(23),"#c9d0df")
    text(f"{day}   /   "+("SIMULATED PREVIEW" if preview else {"gathering":"THE GATHERING","living":"THE LIVING UNIVERSE","eternal":"THE ETERNAL SKY"}[phase]),818,font(15),"#a2aac0")
    output=BytesIO();img.save(output,"PNG");return output.getvalue()
