"""Three designs for the same 1280 x 720 upgrade choice."""

from dataclasses import dataclass
from random import Random

from PIL import Image

import pixel
import upgrades
from printwork import CORAL, FAINT, ICE, ITEMS, LIGHT, MINT, OUT, ROOT, VIOLET, Page, cut, font


@dataclass(frozen=True)
class Choice:
    uid: str
    synergy: str
    bonus: str
    description: tuple[str, str]
    stat: str
    old: str
    new: str

    @property
    def title(self):
        return ITEMS[self.uid]['name']

    @property
    def tone(self):
        return ITEMS[self.uid]['tone']

    @property
    def color(self):
        return MINT if self.tone == 'mint' else CORAL


CHOICES = (
    Choice('luck', 'Охота за добычей', '+25%', ('к шансу выпадения', 'дропа'), 'Шанс дропа', '0%', '25%'),
    Choice('pierce', '', '+1', ('пробитие цели', 'для всех пуль'), 'Пробитие', '0', '1'),
    Choice('crit', 'Точный выстрел', '+12%', ('шанс крита', '(x2 урон)'), 'Шанс крита', '0%', '12%'),
)

PLATE_EDGE = ['#a8b1df', '#8183b4', '#56547e', '#3c3d63', '#343451', '#43436c', '#656697', '#9299ce']
HOT_EDGE = ['#ffe0c8', '#ffbe9d', '#ff926b', '#e2653f', '#ae4658', '#e2653f', '#ff926b', '#ffbe9d']
COOL_EDGE = ['#edffeb', '#bbf2d5', MINT, '#64b8a5', '#468287', '#64b8a5', MINT, '#bbf2d5']
CHARCOAL = '#10101f'
INK = '#191a30'
LILAC = '#beb5f6'


def edge(choice):
    return HOT_EDGE if choice.tone == 'coral' else COOL_EDGE


class Screen(Page):
    def __init__(self, bg='#0e0f1e'):
        super().__init__(1280, 720, bg)

    def key(self, x, y, label, color=ICE, active=False):
        half = 17 if len(label) == 1 else 27
        self.shape(cut(x-half, y-15, half*2, 34, 4), '#0b0b17')
        self.shape(cut(x-half, y-16, half*2, 33, 4), color if active else '#525579')
        self.shape(cut(x-half+2, y-14, half*2-4, 27, 3), color if active else '#22233b')
        self.box(x-half+4, y-16, half*2-8, 2, LIGHT if active else '#9196c1')
        self.text(x, y-1, label, 17, INK if active else color, 'RussoOne')

    def hints(self):
        for x, key, name, color in [(200, 'R', 'Переброс', MINT), (546, 'X', 'Исключить', CORAL),
                                    (918, 'Tab', 'Пропустить', LIGHT)]:
            self.key(x, 651, key, color)
            off = 42 if key == 'Tab' else 31
            self.text(x+off, 650, name, 17, color, weight=600, align='l')
            if key != 'Tab':
                off += font('GolosText', 17, 600).getlength(name)+7
                self.text(x+off, 651, '(осталось: 1)', 16, FAINT, align='l')

    def effect(self, x, y, choice, left=False):
        bonus = choice.bonus + ' '
        label, second = choice.description
        size = 18
        tw = font('GolosText', size, 700).getlength(bonus)
        w = tw + font('GolosText', size, 500).getlength(label)
        start = x if left else x-round(w/2)
        self.text(start, y, bonus, size, choice.color, weight=700, align='l')
        self.text(start+tw, y, label, size, ICE, align='l')
        self.text(x, y+24, second, size, ICE, align='l' if left else 'm')

    def arrow(self, x, y, color, scale=1):
        pts = [(-9,-1), (2,-1), (2,-5), (9,0), (2,5), (2,1), (-9,1)]
        self.shape([(x+dx*scale, y+dy*scale) for dx,dy in pts], color)

    def stat(self, x, y, choice):
        self.text(x-123, y, choice.stat, 16, FAINT, align='l')
        self.text(x+30, y-1, choice.old, 17, ICE, 'IBMPlexMono', align='r')
        self.arrow(x+52, y, choice.color)
        self.text(x+123, y-1, choice.new, 18, choice.color, 'IBMPlexMono', align='r')

    def synergy(self, x, y, choice, left=False):
        if choice.synergy:
            self.text(x, y, 'Синергия: ' + choice.synergy, 14, LILAC, weight=500, align='l' if left else 'm')

    def rank(self, x, y, choice):
        self.text(x, y, 'Ранг 0/1', 15, choice.color, 'IBMPlexMono')
        for s in [-1, 1]:
            self.diamond(x+s*52, y, 3, choice.color)
            self.stroke([(x+s*60, y), (x+s*89, y)], '#515478', 2)

    def spark(self, x, y, r, color):
        t = max(1, r//4)
        self.shape([(x-r, y), (x-t, y-t), (x, y-r), (x+t, y-t), (x+r, y),
                    (x+t, y+t), (x, y+r), (x-t, y+t)], color)


def bolt(page, x, y):
    page.shape(cut(x-7, y-7, 14, 15, 4), '#10121f')
    page.shape(cut(x-5, y-6, 10, 11, 3), '#55577a')
    page.shape([(x-5,y-3),(x-2,y-6),(x+2,y-6),(x+3,y-5),(x-5,y+2)], '#a3a8cf')
    page.stroke([(x-3,y+3), (x+3,y-3)], '#272a43', 2)


def tesla(selected):
    page = Screen('#0d0e1b')
    # Empty dark middle and low-contrast traces at the chassis edges.
    for dx, sign in [(0, 1), (1279, -1)]:
        for Y, sy in [(0, 1), (719, -1)]:
            for j in range(3):
                x = dx + sign * (24+j*15)
                y = Y + sy * (24+j*15)
                w = (320-71*j) if Y == 0 else (320-112*j)
                page.stroke([(x,y+sy*220), (x,y+sy*58), (x+sign*58,y), (x+sign*w,y)], '#1d1f38', 2)
                page.diamond(x+sign*w,y,4, '#313453')
                page.diamond(x,y+sy*220,3, '#313453')

    page.text(640, 87, 'УРОВЕНЬ 1!', 32, VIOLET, 'PressStart2P')
    page.text(640, 83, 'УРОВЕНЬ 1!', 32, LIGHT, 'PressStart2P')
    for s in (-1, 1):
        page.stroke([(640+s*192, 83),(640+s*293, 83)], '#494b75', 2)
        for j, color in enumerate((FAINT, VIOLET, '#474665')):
            page.diamond(640+s*(191+j*17),83,7-j, color)
    page.text(640, 135, 'Выберите одно улучшение (клик или клавиши 1, 2, 3)', 18, FAINT)

    for i, (cx, item) in enumerate(zip((282, 640, 998), CHOICES)):
        active = i == selected
        x, y = cx-162, 177 if active else 194
        w, h = 324, 386
        palette = edge(item)
        panels = ['#3c3c5c', '#343653', '#2b2c48', '#24253d'] if active else ['#292b45', '#25273e', '#1e2036', '#191a2c']
        page.shape(cut(x, y+7, w, h, 18), '#14172c')
        if active:
            page.shape(cut(x-4, y-4, w+8, h+9, 21), palette[5])
        page.bevel(cut(x,y,w,h,18), cut(x+6,y+6,w-12,h-12,15), palette if active else PLATE_EDGE, '#0d0e20')
        page.shape(cut(x+8,y+8,w-16,h-16,14), panels[0])
        page.shape(cut(x+11,y+11,w-22,h-22,12), panels[2])
        page.shape([(x+11,y+23), (x+23,y+11), (x+260,y+11), (x+11,y+169)], panels[1])
        page.shape([(x+11,y+327), (x+w-12,y+227), (x+w-12,y+h-24), (x+w-24,y+h-12), (x+24,y+h-12), (x+11,y+h-25)], panels[3])
        for s in [-1, 1]:
            a = cx + s*145
            page.stroke([(a, y+59), (a, y+102), (a-s*24,y+126), (cx+s*70,y+126), (cx+s*52,y+108)], panels[0], 2)
            for k in range(4):
                b = cx+s*(90+10*k)
                page.stroke([(b,y+349),(b+s*6,y+359)], '#434561', 3)
        for rx in (x+23, x+w-23):
            for ry in (y+23, y+h-23):
                bolt(page, rx, ry)
        page.box(x+38, y+18, 248, 10, '#17182a')
        if active:
            pts = [(cx+dx, y+23+dy) for dx,dy in [(-124,0),(-83,0),(-65,-6),(-61,1),(-35,-12),(-40,2),(-22,-7),
                                                    (-17,0),(0,7),(15,-8),(18,-3),(47,-10),(40,2),(68,-4),(76,0),(124,0)]]
            page.stroke(pts, palette[4], 7)
            page.stroke(pts, palette[2], 4)
            page.stroke(pts, palette[0], 2)
            for side in (-1, 1):
                page.spark(cx+side*69, y+21, 7, LIGHT)
        else:
            page.box(x+38, y+22, 248, 3, palette[4])
            page.box(x+38, y+22, 248, 1, item.color)

        page.shape(pixel.oval(cx,y+87,57,n=16), panels[0])
        page.shape(pixel.oval(cx,y+85,55,n=16), '#141424')
        img = pixel.render(getattr(upgrades,item.uid), item.tone, True)
        page.paste(img, cx, y+84, 102 if active else 94)
        page.rank(cx, y+152, item)
        page.text(cx, y+183, item.title, 24, LIGHT, 'RussoOne')
        page.effect(cx, y+216, item)
        page.box(x+33, y+261, w-66, 2, '#141629')
        page.box(x+33, y+263, w-66, 1, '#484863')
        page.stat(cx, y+285, item)
        page.synergy(cx, y+312, item)
        page.text(cx-22, y+351, 'Клавиша', 15, item.color if active else FAINT, weight=600)
        page.key(cx+43, y+351, str(i+1), item.color if active else ICE, active)
    page.hints()
    return page


def chevron(page, x, y, w, h, color, shade):
    page.shape([(x, y-h), (x+w, y-h), (x+w+h*.6, y), (x+w, y+h), (x, y+h), (x+h*.6, y)], color)
    page.shape([(x+h*.6, y), (x+w+h*.6, y), (x+w, y+h), (x, y+h)], shade)


def slab(selected):
    page = Screen('#0f101d')
    page.shape([(0,0), (370,0), (0,560)], '#15172b')
    page.shape([(1280,0), (1280,720), (736,720)], '#16182c')
    for x in range(12,1280,16):
        for y in range(12,720,16):
            if (x < 75 or x > 1200) and 144 < y < 602:
                page.box(x,y,2,2, '#323452')

    for j, (c, s) in enumerate([('#484677','#35345b'),('#7976b5','#625e99'),('#cbcffa','#9aa9d5')]):
        chevron(page, 85+j*19, 103, 13, 25, c, s)
    page.text(166, 105, 'УРОВЕНЬ 1!', 48, LIGHT, 'RussoOne', align='l')
    page.text(88, 163, 'Выберите одно улучшение (клик или клавиши 1, 2, 3)', 18, FAINT, weight=500, align='l')
    page.box(518,102,548,2,'#343550')
    for j in range(10):
        x = 1065+j*13
        page.shape([(x,110), (x+9,96), (x+15,96), (x+6,110)], '#4d4b76')

    for i, (cx,item) in enumerate(zip((260,640,1020),CHOICES)):
        x, y = cx-174, 206 if selected == i else 225
        w, h = 348, 336
        active = selected == i
        palette = edge(item)
        cutout = (28, 4, 36, 4)
        page.shape(cut(x, y+9, w, h, cutout), palette[4] if active else '#22233a')
        if active:
            page.shape(cut(x-4, y-4, w+8, h+8, cutout), item.color)
        page.bevel(cut(x,y,w,h,cutout), cut(x+3,y+3,w-6,h-6,(27,3,35,3)),
                   palette if active else PLATE_EDGE, '#343452' if active else '#20223a')
        a = '#454361' if active else '#2b2d47'
        b = '#2b2c48' if active else '#1c1e31'
        page.shape([(x+3,y+29), (x+29,y+3), (x+225,y+3), (x+128,y+106), (x+3,y+106)], a)
        page.shape([(x+w-3,y+44), (x+w-3,y+299), (x+311,y+h-3), (x+112,y+h-3)], b)
        page.shape([(x+3,y+28), (x+26,y+5), (x+26,y+96), (x+10,y+114), (x+3,y+114)], palette[3])
        page.shape([(x+3,y+28), (x+11,y+20), (x+11,y+97), (x+3,y+110)], palette[1])
        page.shape([(x+3,y+218), (x+25,y+188), (x+25,y+333), (x+3,y+332)], palette[4])
        page.shape([(x+3,y+218), (x+10,y+205), (x+10,y+333), (x+3,y+332)], palette[2])
        chevron(page,x-4,y+161,13,40,palette[2],palette[4])
        chevron(page,x+11,y+161,7,32,palette[1],palette[3])
        page.paste(Image.open(OUT / f'{item.uid}.png'),x+87,y+63,82)
        page.text(x+147, y+50, 'Ранг 0/1', 18, item.color, 'RussoOne', align='l')
        for j in range(5 if i == 2 else 3):
            xx = x+148+j*22
            page.shape([(xx,y+84), (xx+5,y+70), (xx+21,y+70), (xx+16,y+84)], item.color if j == 0 else '#646695')
        page.key(x+w-35, y+38, str(i+1), item.color if active else ICE, active)

        page.text(x+46,y+137,item.title,24,LIGHT,'RussoOne',align='l')
        page.effect(x+46, y+176, item, left=True)
        page.synergy(x+46,y+234,item,left=True)
        page.shape(cut(x+38,y+260,288,57,(2,2,17,2)), '#17192c' if active else '#141625')
        page.box(x+40,y+259,284,2,'#505271')
        page.text(x+51,y+287,item.stat,16,ICE,weight=550,align='l')
        page.text(x+207,y+287,item.old,22,FAINT,'RussoOne',align='r')
        page.arrow(x+229,y+287,item.color,1.45)
        page.text(x+312,y+287,item.new,25,item.color,'RussoOne',align='r')
        if active:
            for j in range(3):
                xx = x+136+j*26
                page.shape([(xx,y+354), (xx+8,y+343), (xx+24,y+343), (xx+16,y+354)], palette[j+1])
    page.box(86, 604, 1108, 2, '#343550')
    page.hints()
    return page


def gem(page,x,y,item,active):
    palette = edge(item)
    dark = '#24414d' if item.tone == 'mint' else '#4a2c44'
    mid = '#3c7072' if item.tone == 'mint' else '#8d4359'
    def facets(w,h):
        return [(x,y-h), (x+w,y-int(h*.43)), (x+w,y+int(h*.4)), (x,y+h),
                (x-w,y+int(h*.4)), (x-w,y-int(h*.43))]

    for sign in [-1,1]:
        for j in (0,1):
            k = sign*(1.15 if active else 1)
            top = x+(72+j*14)*k, y-34+39*j
            low = x+35*k,y+39
            root = x+35*k,y-9+j*10
            tip = x+64*k,y+17+j*10
            page.shape([low,root,top], palette[3] if active else mid)
            page.shape([low,top,tip], palette[4] if active else dark)
            page.stroke([root,top,tip], palette[1] if active else mid, 2)
        if active:
            page.diamond(x+sign*105, y-20, 5, palette[1])
            page.diamond(x+sign*71, y+46, 3, palette[2])
            page.spark(x+sign*59, y-47, 7, palette[1])

    outer = facets(56, 68) if active else facets(51, 61)
    inner = facets(42, 46)
    page.bevel(outer, inner,
               [palette[1],palette[3],palette[4],palette[2],palette[1],palette[0]] if active
               else [palette[2],mid,dark,mid,palette[3],palette[1]], '#161625')
    splits = [palette[2],palette[4],mid,palette[1],palette[2],palette[1]] if active else [palette[3],dark,mid,palette[3],mid,palette[2]]
    for j, color in enumerate(splits):
        page.shape([outer[j],inner[j],inner[(j+1)%6]],color)
    center = facets(39,43)
    page.shape(center, '#231f35')
    page.shape([center[5],center[0],center[1], (x-27,y-1)], dark)
    page.shape([center[3],center[4],center[5],(x-27,y-1)], dark)
    page.shape([center[5],center[0],(x-14,y-25)], mid)
    page.shape([center[1],center[2],(x+28,y+4)], dark)
    for j in [0,2,4]:
        a,b = outer[j],outer[j+1]
        page.stroke([a,b], palette[0] if active else palette[2], 2)
    page.spark(x-36, y-41 if active else y-37, 11 if active else 6, LIGHT)
    art = pixel.render(getattr(upgrades, item.uid), item.tone, False, glyph_only=True)
    page.paste(art,x,y,96 if active else 84)


def crystal(selected):
    page = Screen('#101122')
    rng = Random(32)
    for i in range(135):
        x = rng.randint(3,1276)
        y = rng.randint(3,532)
        if 387 < x < 893 and y < 150:
            continue
        if i%8 == 0:
            page.spark(x,y,4, '#7774a0')
        else:
            page.diamond(x,y,rng.choice([1,1,2]),rng.choice(['#474569','#615e89','#353350']))
    for x,s in [(0,1),(1279,-1)]:
        for ox,h in [(0,377),(77,267),(150,120),(235,69)]:
            ox = x+s*ox
            apex = (ox+s*37,720-h)
            page.shape([(ox-s*44,720),apex,(ox+s*110,720-h//3),(ox+s*202,720)], '#1f1f37')
            page.shape([(ox-s*44,720),apex,(ox+s*34,720)],'#2b2c48')
            page.shape([(ox+s*34,720),apex,(ox+s*103,720)],'#18192c')

    letters = 'УРОВЕНЬ 1!'
    face = font('PixelifySans', 56, 700)
    pen = 640 - sum(face.getlength(letter)+3 for letter in letters)/2
    for letter in letters:
        page.text(pen,77,letter,56,'#514b85','PixelifySans',700,align='l')
        page.text(pen,73,letter,56,LIGHT,'PixelifySans',700,align='l')
        pen += face.getlength(letter)+3
    for s in (-1,1):
        page.stroke([(640+s*194,74),(640+s*307,74)],'#605d90',2)
        page.spark(640+s*203,74,11,LILAC)
        page.spark(640+s*312,74,6,VIOLET)
    page.text(640, 122, 'Выберите одно улучшение (клик или клавиши 1, 2, 3)', 18, FAINT)

    for i,(cx,item) in enumerate(zip((282,640,998),CHOICES)):
        active = selected == i
        y = 156 if active else 177
        palette = edge(item)
        def panel(d):
            return [(cx-157+d,y+96+d), (cx-56,y+55+d), (cx+56,y+55+d), (cx+157-d,y+96+d),
                    (cx+157-d,y+354-d),(cx+124-d,y+387-d),(cx,y+407-d),
                    (cx-124+d,y+387-d),(cx-157+d,y+354-d)]
        edge_a = '#353654' if not active else '#474565'
        edge_b = '#24253f' if not active else '#31304e'
        page.bevel(panel(0),panel(6 if active else 4),
            [palette[0],palette[2],palette[1],palette[2],palette[3],palette[4],palette[3],palette[2],palette[1]]
            if active else [PLATE_EDGE[0],*PLATE_EDGE], '#141427')
        page.shape(panel(9),edge_b)
        page.shape([(cx-148,y+105),(cx-57,y+64),(cx+57,y+64),(cx+148,y+105),(cx-148,y+210)],edge_a)
        for s in (-1,1):
            page.shape([(cx+s*148,y+252), (cx+s*148,y+345), (cx+s*97,y+377), (cx+s*114,y+345)],edge_a)
            page.shape([(cx+s*148,y+345),(cx+s*115,y+378),(cx,y+398),(cx+s*47,y+377)],'#1a1a2e')
            page.stroke([(cx+s*134,y+113),(cx+s*134,y+145),(cx+s*128,y+151)],'#62628c',2)
            page.diamond(cx+s*128, y+151,3, palette[2])
        gem(page,cx,y+71,item,active)
        page.text(cx, y+166, item.title, 24, LIGHT, 'RussoOne')
        page.rank(cx, y+195, item)
        page.effect(cx, y+230, item)
        page.synergy(cx, y+284, item)
        page.box(cx-99, y+305, 198, 1, '#62658e')
        page.diamond(cx,y+305,5, item.color)
        page.stat(cx, y+331, item)
        page.diamond(cx,y+378,34, '#161626')
        page.diamond(cx,y+378,30, item.color if active else VIOLET)
        page.diamond(cx,y+378,27, item.color if active else '#22223b')
        page.text(cx,y+376,str(i+1),22,INK if active else LIGHT,'RussoOne')
    page.hints()
    return page


def concepts():
    # The download contains just one frame per design. Extra hover states
    # are for the in-browser simulator, not part of the artist's ZIP.
    ui = ROOT / 'public' / 'ui'
    ui.mkdir(exist_ok=True)
    for index, method in enumerate((tesla,slab,crystal), 1):
        for selected in range(3):
            frame = method(selected)
            path = OUT / f'cards_concept{index}.png' if selected == 1 else ui / f'hover{index}-{selected}.png'
            frame.save(path)