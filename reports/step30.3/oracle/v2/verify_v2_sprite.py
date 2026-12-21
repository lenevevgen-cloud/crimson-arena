"""Проверка порта sprite64: Python побайтно против TS-оракула (сетки, part-индексы, RGBA, силуэт)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "port2"))
import sprite64 as S  # noqa: E402

ref = json.load(open(sys.argv[1], encoding="utf-8"))
ok = True
for skin in ("base", "premium"):
    chars, part = S.compose(skin)
    r = ref["skins"][skin]
    same_chars = chars == r["chars"]
    same_part = part == r["part"]
    same_rgba = S.to_rgba(chars, skin) == bytes(r["rgba"])
    print(f"{skin:8} chars={same_chars} part={same_part} rgba={same_rgba}")
    ok &= same_chars and same_part and same_rgba
chars, _ = S.compose("base")
same_sil = S.silhouette_rgba(chars) == bytes(ref["silhouette"])
print("silhouette", same_sil)
ok &= same_sil
print("OK" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
