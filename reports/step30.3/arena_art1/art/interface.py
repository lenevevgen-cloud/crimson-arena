"""Build viewer-only graphics. None of these are in the illustration pack."""

from random import Random

import numpy as np
from PIL import Image, ImageDraw

from printwork import ROOT


UI = ROOT / 'public' / 'ui'
UI.mkdir(exist_ok=True)

TYPE = {
    'A': ['0111110', '1111111', '1100011', '1100011', '1111111', '1111111', '1100011', '1100011', '1100011'],
    'I': ['111111', '111111', '001100', '001100', '001100', '001100', '001100', '111111', '111111'],
    'R': ['1111110', '1111111', '1100011', '1100011', '1111110', '1111100', '1101110', '1100111', '1100011'],
    'T': ['1111111', '1111111', '0011100', '0011100', '0011100', '0011100', '0011100', '0011100', '0011100'],
    '3': ['1111110', '1111111', '0000011', '0011110', '0011110', '0000011', '0000011', '1111111', '1111110'],
    '_': ['000000', '000000', '000000', '000000', '000000', '000000', '000000', '111111', '111111'],
    'C': ['0111110', '1111111', '1100011', '1100000', '1100000', '1100000', '1100011', '1111111', '0111110'],
    'O': ['0111110', '1111111', '1100011', '1100011', '1100011', '1100011', '1100011', '1111111', '0111110'],
    'N': ['1100011', '1110011', '1111011', '1111011', '1101111', '1101111', '1100111', '1100011', '1100011'],
    'S': ['0111111', '1111111', '1100000', '1111110', '0111111', '0000011', '0000011', '1111111', '1111110'],
}


def wordmark():
    txt = 'AI_ART3_ICONS'
    width = sum(len(TYPE[c][0])+1 for c in txt)-1
    face = Image.new('RGBA', (width*8, 10*8))
    draw = ImageDraw.Draw(face)
    for offset, left, right in [(8, '#646399', '#5934a6'), (5, '#b1b0db', '#8057d6'), (0, '#f4f4ff', '#b495ff')]:
        x = 0
        for i, letter in enumerate(txt):
            for y, row in enumerate(TYPE[letter]):
                for dx, val in enumerate(row):
                    if val == '1':
                        xx, yy = (x+dx)*8, y*8+offset
                        draw.rectangle((xx,yy,xx+7,yy+7),fill=left if i < 7 else right)
            x += len(row)+1
    face.save(UI / 'wordmark.png', optimize=True)


def banner():
    original = Image.open(ROOT / 'art' / 'skyline.png').convert('RGB')
    out = Image.new('RGB', (2488,650), '#040518')
    out.paste(original, (316,-10))
    d = ImageDraw.Draw(out)
    rng = Random(8)
    for _ in range(28):
        x,y = rng.randint(0,315), rng.randint(0,649)
        d.rectangle((x,y,x+1,y+1), rng.choice(['#513f86','#7268bb','#33215e']))
    out.quantize(colors=143, dither=Image.Dither.NONE).save(UI / 'horizon.png', optimize=True)
    # Leave open sky above the moon for a short, narrow phone header.
    mobile = Image.new('RGB', (1390,700), '#040518')
    mobile.paste(original.crop((450,0,1840,568)), (0,132))
    sky = original.crop((450,0,1840,66)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    mobile.paste(sky.resize((1390,132), Image.Resampling.NEAREST))
    img = np.array(mobile, dtype=float)
    exposure = np.interp(np.arange(1390), [0, 540, 846], [.23, .28, 1])
    img = (img-[4,5,24]) * exposure[None, :, None] + [4,5,24]
    mobile = Image.fromarray(np.clip(img, 0,255).astype('uint8'))
    mobile.quantize(colors=122, dither=Image.Dither.NONE).save(UI / 'horizon-small.png', optimize=True)


if __name__ == '__main__':
    wordmark()
    banner()