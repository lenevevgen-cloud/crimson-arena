"""Добавляет в PixelifySans.ttf два кириллических глифа, которых нет во всех подмножествах Fontsource:
  U+041E «О» — копия латинской O этого же шрифта (кириллическая О по начертанию совпадает с латинской; вес меняется так же);
  U+041F «П» — глиф PressStart2P (пиксельный, с буквой П), масштабирован под высоту заглавных PixelifySans и ширину O;
             статический (не меняется по весу оси wght) — отмечено в отчёте.
Идемпотентен: если U+041E уже есть — ничего не делает. Запуск: python tools/fix_pixelify_cyr.py art/fonts"""
import copy
import os
import sys

from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.boundsPen import BoundsPen

FONTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'art', 'fonts')
PX = os.path.join(FONTS, 'PixelifySans.ttf')
PS = os.path.join(FONTS, 'PressStart2P.ttf')

px = TTFont(PX)
if 0x41E in px.getBestCmap():
    print('U+041E уже есть — пропуск')
    raise SystemExit(0)

ps = TTFont(PS)
cmap_px = px.getBestCmap()
o_name = cmap_px[ord('O')]
ps_name = ps.getBestCmap()[0x41F]

# таблицы декодируем до смены порядка глифов (см. merge_var.py)
glyf = px['glyf']
hmtx = px['hmtx']
gvar = px['gvar']
order = px.getGlyphOrder()

# О: копия латинской O
new_o = 'uni041E'
glyf.glyphs[new_o] = copy.deepcopy(glyf[o_name])
hmtx.metrics[new_o] = hmtx.metrics[o_name]
if o_name in gvar.variations:
    gvar.variations[new_o] = copy.deepcopy(gvar.variations[o_name])

# П: глиф PressStart2P, масштаб по bounds O (ширина) и по высоте заглавных (cap = bounds O yMax)
o_bounds = BoundsPen(px.getGlyphSet())
px.getGlyphSet()[o_name].draw(o_bounds)
ox0, oy0, ox1, oy1 = o_bounds.bounds
ps_set = ps.getGlyphSet()
pb = BoundsPen(ps_set)
ps_set[ps_name].draw(pb)
px0, py0, px1, py1 = pb.bounds
sx = (ox1 - ox0) / (px1 - px0)
sy = (oy1 - 0) / (py1 - py0)     # высота: от baseline до cap O (oy1 = 631)
adv = hmtx.metrics[o_name][0]
pen = TTGlyphPen(None)
ps_set[ps_name].draw(TransformPen(pen, (sx, 0, 0, sy, ox0 - px0 * sx, -py0 * sy)))
new_p = 'uni041F'
glyf.glyphs[new_p] = pen.glyph()
glyf.glyphs[new_p].recalcBounds(glyf)
hmtx.metrics[new_p] = (adv, glyf.glyphs[new_p].xMin if hasattr(glyf.glyphs[new_p], 'xMin') else ox0)
gvar.variations[new_p] = []

names = order + [new_o, new_p]
px.setGlyphOrder(names)
gvar.glyphCount = len(names)
for n in names:
    if n not in gvar.variations:
        gvar.variations[n] = []
px['maxp'].numGlyphs = len(names)
for st in px['cmap'].tables:
    if st.isUnicode():
        st.cmap[0x41E] = new_o
        st.cmap[0x41F] = new_p
px['post'].formatType = 2.0
px['post'].extraNames = []
px['post'].mapping = {}
px.save(PX)
chk = TTFont(PX).getBestCmap()
print('OK: U+041E', chk.get(0x41E), 'U+041F', chk.get(0x41F), 'масштаб П: sx=%.3f sy=%.3f' % (sx, sy), 'глифов', len(names))
