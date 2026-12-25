"""Run `python art/export.py` to reproduce the PNGs and the PNG-only ZIP."""

from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image

import pixel
import upgrades
import shop
import skills
from printwork import FAINT, GROUPS, ITEMS, LIGHT, OUT, ROOT, Page, cut


ZOOM_IDS = ['damage', 'vampirism', 'sur_field_repair', 'loot_elite',
            'mob_phantom', 'time_dilation', 'pain_fury', 'ice_aura']


def sprites():
    OUT.mkdir(exist_ok=True, parents=True)
    for group, module in zip(GROUPS, (upgrades, skills, shop), strict=True):
        for item in group['items']:
            name = item['uid']
            im = pixel.render(getattr(module, name), item['tone'], group['id'] == 'skills')
            im.resize((512, 512), Image.Resampling.NEAREST).save(OUT / f'{name}.png', optimize=True)


def preview():
    step = 286
    height = 100 + 3 * 116 + 8 * 273
    width = 2 * 48 + 8 * step
    page = Page(width, height, '#10111d')
    y = 28
    for group in GROUPS:
        page.box(58, y+35, 6, 38, '#a9a0f5')
        page.text(90, y+56, group['title'], 38, LIGHT, 'RussoOne', align='l')
        page.text(width-62, y+56, str(len(group['items'])), 26, FAINT, 'IBMPlexMono', align='r')
        page.box(476, y+55, width-616, 2, '#343550')
        y += 116
        for i, entry in enumerate(group['items']):
            cx = 48 + (i % 8)*step + step//2
            top = y + (i//8)*273
            page.shape(cut(cx-136, top, 272, 258, 10), '#1b1c2c')
            uid = entry['uid']
            page.paste(Image.open(OUT / f'{uid}.png'), cx, top+100, 160)
            page.text(cx, top+206, entry['name'], 20, LIGHT, weight=560)
            page.text(cx, top+234, uid, 17, FAINT, 'IBMPlexMono')
        y += ((len(group['items'])+7)//8)*273
    page.save(OUT / 'icons_new.png')


def proof():
    page = Page(2520, 1440, '#10111d')
    for i, uid in enumerate(ZOOM_IDS):
        cx = 345 + i%4 * 610
        cy = 337 + i//4 * 684
        sprite = Image.open(OUT / f'{uid}.png')
        page.paste(sprite, cx, cy, 512)
        page.text(cx, cy+302, ITEMS[uid]['name'], 32, LIGHT, 'RussoOne')
        page.text(cx, cy+350, uid, 26, FAINT, 'IBMPlexMono')
        page.box(cx-210, cy+276, 420, 2, '#31334d')
    page.save(OUT / 'icons_zoom.png')


def archive():
    other = ['icons_new', 'icons_zoom', 'cards_concept1', 'cards_concept2', 'cards_concept3']
    with ZipFile(ROOT/'public'/'AI_ART3_ICONS.zip', 'w', ZIP_DEFLATED) as pack:
        for name in [*ITEMS, *other]:
            filename = f'{name}.png'
            pack.write(OUT / filename, filename)


if __name__ == '__main__':
    from screens import concepts
    sprites()
    preview()
    proof()
    concepts()
    archive()