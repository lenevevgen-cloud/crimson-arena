"""Сборка шрифтов пака ИИ1 (восстановление, без сети к Google Fonts).
Источник — npm-пакеты Fontsource (@fontsource — статические подмножества WOFF2, @fontsource-variable — вариативные).
Каждое семейство — один TTF со всеми нужными символами (кириллица + латиница): кириллица и латиница — подмножества.
Вариативные (GolosText, PixelifySans) — ручное слияние с сохранением осей (tools/merge_var.py).
Статические (RussoOne, IBMPlexMono, PressStart2P) — fontTools.merge.
Запуск: python tools/build_fonts.py <папка с WOFF2 из npm-пакетов> <куда положить TTF>  (см. REPORT_art1_restore.md)"""
import os
import sys

from fontTools.ttLib import TTFont
from fontTools.merge import Merger

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_var import merge_variable  # noqa: E402

SRC = sys.argv[1]
OUT = sys.argv[2]
VAR = {
    'GolosText.ttf': ('v-golos-text/package/files/golos-text-cyrillic-wght-normal.woff2',
                      'v-golos-text/package/files/golos-text-latin-wght-normal.woff2'),
    'PixelifySans.ttf': ('v-pixelify-sans/package/files/pixelify-sans-cyrillic-wght-normal.woff2',
                         'v-pixelify-sans/package/files/pixelify-sans-latin-wght-normal.woff2'),
}
STATIC = {
    'RussoOne.ttf': ('russo-one/package/files/russo-one-cyrillic-400-normal.woff2',
                     'russo-one/package/files/russo-one-latin-400-normal.woff2'),
    'IBMPlexMono.ttf': ('ibm-plex-mono/package/files/ibm-plex-mono-cyrillic-400-normal.woff2',
                        'ibm-plex-mono/package/files/ibm-plex-mono-latin-400-normal.woff2'),
    'PressStart2P.ttf': ('press-start-2p/package/files/press-start-2p-cyrillic-400-normal.woff2',
                         'press-start-2p/package/files/press-start-2p-latin-400-normal.woff2'),
}
os.makedirs(OUT, exist_ok=True)
tmp_dir = os.path.join(OUT, '_tmp')
os.makedirs(tmp_dir, exist_ok=True)


def to_ttf(rel, tag):
    path = os.path.join(SRC, rel)
    if not os.path.exists(path):
        raise SystemExit(f'нет файла источника: {path}')
    t = TTFont(path)
    t.flavor = None
    out = os.path.join(tmp_dir, f'{tag}.ttf')
    t.save(out)
    return out


for name, (a, b) in VAR.items():
    merged = os.path.join(tmp_dir, name + '.var.ttf')
    merge_variable(to_ttf(a, name + '.a'), to_ttf(b, name + '.b'), merged)
    os.replace(merged, os.path.join(OUT, name))
    print('OK', name, 'вариативный')

for name, (a, b) in STATIC.items():
    m = Merger().merge([to_ttf(a, name + '.a'), to_ttf(b, name + '.b')])
    m.save(os.path.join(OUT, name))
    t = TTFont(os.path.join(OUT, name))
    print('OK', name, 'статический, глифов', len(t.getGlyphOrder()))

for f in os.listdir(tmp_dir):
    os.remove(os.path.join(tmp_dir, f))
os.rmdir(tmp_dir)
