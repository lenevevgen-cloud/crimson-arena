"""Слияние двух вариативных подмножеств (кириллица + латиница) в один вариативный TTF.
База — кириллица; латинские глифы переносятся с glyf/gvar/hmtx; cmap — объединение. Оси fvar должны совпасть."""
import copy, sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable


def axes(t):
    return [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in t['fvar'].axes]


def merge_variable(base_path, add_path, out_path):
    base = TTFont(base_path)
    add = TTFont(add_path)
    for t in (base, add):
        t.flavor = None
    if axes(base) != axes(add):
        raise SystemExit(f'оси не совпадают: {axes(base)} vs {axes(add)}')
    bo = base.getGlyphOrder()
    ao = add.getGlyphOrder()
    clash = [n for n in ao if n in set(bo)]  # общие имена (.notdef, space, uni00A0...): берём глиф базы
    # композиты: добавляем все компоненты
    need = set(ao)
    stack = list(ao)
    while stack:
        n = stack.pop()
        g = add['glyf'][n]
        if g.isComposite():
            for c in g.components:
                if c.glyphName not in need:
                    need.add(c.glyphName)
                    stack.append(c.glyphName)
    new_names = [n for n in need if n not in set(bo)]
    names = bo + new_names
    gl = base['glyf']  # таблицы декодируются ДО смены порядка глифов (иначе gvar читается с новым числом глифов)
    hm = base['hmtx']
    gv = base['gvar']
    add_gv = add['gvar']
    add_gl = add['glyf']
    add_hm = add['hmtx']
    base.setGlyphOrder(names)
    for n in new_names:
        gl.glyphs[n] = add_gl[n]
        hm.metrics[n] = add_hm.metrics[n]
        if n in add_gv.variations:
            gv.variations[n] = add_gv.variations[n]
    # cmap: объединение юникод-таблиц
    cm_base = base['cmap']
    add_map = add.getBestCmap()
    for st in cm_base.tables:
        if not st.isUnicode():
            continue
        name_set = set(names)
        for cp, n in add_map.items():
            if cp not in st.cmap and n in name_set:
                st.cmap[cp] = n
    # имена: гарантируем набор глифов в post (format 2 перезапишется)
    base['post'].formatType = 2.0
    base['post'].extraNames = []
    base['post'].mapping = {}
    base['maxp'].numGlyphs = len(names)
    base['gvar'].glyphCount = len(names)
    for n in names:  # gvar: у каждого глифа есть запись (пустой список, если вариаций нет)
        if n not in base['gvar'].variations:
            base['gvar'].variations[n] = []
    base.save(out_path)
    m = TTFont(out_path)
    cmap = m.getBestCmap()
    cyr = sum(1 for c in cmap if 0x410 <= c <= 0x44F)
    lat = sum(1 for c in cmap if 0x41 <= c <= 0x7A)
    print(f'{out_path.split("/")[-1]}: {len(names)} глифов, кириллица {cyr}, латиница {lat}, fvar={"fvar" in m} оси={axes(m)}')
    return m


if __name__ == '__main__':
    merge_variable(sys.argv[1], sys.argv[2], sys.argv[3])
