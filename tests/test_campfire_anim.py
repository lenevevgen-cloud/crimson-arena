"""Анимация костра лагеря (шаг 30.3, пункт 4п): порт reference/scene_ai2/animatedCampfire.ts.

Проверки:
- фаза цикла периодична: t и t + FIRE_PERIOD дают один кадр; FIRE_PERIOD = 1.6 с;
- кадр огня побайтно совпадает с TS-оракулом (MD5 RGBA; фикстура tests/fixtures/campfire_anim_md5.json):
  база с камнями, кадры 0 / T/4 / T/2 / 3T/4 и полный кадр через рендер сцены;
- канон статичного кадра не сломан (MD5 статичного кадра совпадает с оракулом 51c14994);
- разность кадров: изменения относительно базы лежат только в области огня (FIRE_REGION), декор не сдвигается;
- пламя действительно движется: кадры 0 и T/4 различаются.

Запуск: python tests/test_campfire_anim.py
"""
import hashlib
import json
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

from scene_ai2.animated_campfire import FIRE_PERIOD, FIRE_REGION, FireLayer, phase_of  # noqa: E402
from scene_ai2.background import CANVAS  # noqa: E402
from scene_ai2.scene import (  # noqa: E402
    FIRE_HEARTH, FIRE_STATIC, fire_anim, palette_rgb, render_menu_scene, render_menu_surface,
)

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "campfire_anim_md5.json")
with open(FIXTURE, encoding="utf-8") as fh:
    GOLD = json.load(fh)

W, H = CANVAS["W"], CANVAS["H"]
PHASES = [("0", 0.0), ("0.25T", 0.25 * FIRE_PERIOD), ("0.5T", 0.5 * FIRE_PERIOD), ("0.75T", 0.75 * FIRE_PERIOD)]


def _md5(buf) -> str:
    return hashlib.md5(bytes(buf)).hexdigest()


def _t_of_k(k: int, n: int = 32) -> float:
    # Та же формула, что в TS-оракуле (tOf): (k * T) / N; для k = N/4 даёт T/4 и т.д.
    return (k * FIRE_PERIOD) / n


def _changed_outside(a, b, region) -> int:
    """Число пикселей, где RGBA-буферы a и b различаются вне прямоугольника region (координаты холста)."""
    x0, y0, w, h = region
    bad = 0
    for y in range(H):
        for x in range(W):
            if x0 <= x < x0 + w and y0 <= y < y0 + h:
                continue
            o = (y * W + x) * 4
            if a[o] != b[o] or a[o + 1] != b[o + 1] or a[o + 2] != b[o + 2]:
                bad += 1
    return bad


def _composite(base_rgba, patch) -> bytearray:
    """Кадр = база, в которую вставлен RGBA-патч области огня (координаты дизайна -> холст)."""
    out = bytearray(base_rgba)
    x0, y0, w, h = FIRE_REGION
    ox, oy = CANVAS["ox"], CANVAS["oy"]
    for yy in range(h):
        dst = ((y0 + yy + oy) * W + (x0 + ox)) * 4
        out[dst:dst + w * 4] = patch[yy * w * 4:(yy + 1) * w * 4]
    return out


# ------------------------------------------------------------------ тесты

def test_phase_is_periodic() -> None:
    assert FIRE_PERIOD == 1.6, FIRE_PERIOD
    assert phase_of(0.0) == 0.0
    for t in (0.1, 0.37, 0.8, 1.23, 5.5):
        assert phase_of(t) == phase_of(t + FIRE_PERIOD) == phase_of(t + 3 * FIRE_PERIOD), t
    assert 0.0 <= phase_of(1.59) < 1.0
    print("  фаза: период 1.6 с, t и t + kT дают одну фазу")


def test_render_matches_oracle_and_canon() -> None:
    assert _md5(render_menu_scene(CANVAS, FIRE_STATIC)) == GOLD["canon_md5"], "канон статичного кадра изменился"
    print("  канон статичного кадра = оракул 51c14994 (MD5 совпал)")


def test_layer_matches_oracle_frames(base_rgba, layer) -> None:
    assert _md5(base_rgba) == GOLD["hearth_md5"], "база с камнями не совпала с оракулом"
    for name, t in PHASES:
        comp = _composite(base_rgba, layer.patch(t))
        assert _md5(comp) == GOLD["anim_md5"][name], (name, _md5(comp))
    print("  кадры 0 / T/4 / T/2 / 3T/4 побайтно совпали с оракулом (слой поверх базы)")


def test_full_render_matches_oracle(base_rgba) -> None:
    full = render_menu_scene(CANVAS, fire_anim(_t_of_k(8)))  # T/4
    assert _md5(full) == GOLD["anim_md5"]["0.25T"], _md5(full)
    x0, y0, w, h = FIRE_REGION
    canvas_region = (x0 + CANVAS["ox"], y0 + CANVAS["oy"], w, h)  # область огня в пикселях холста
    diff_bad = _changed_outside(full, base_rgba, canvas_region)
    assert diff_bad == 0, f"вне области огня {diff_bad} пикселей отличаются от базы: декор сдвинут"
    print("  полный кадр T/4 = оракул; вне области огня — ни одного отличия от базы (декор не сдвинут)")


def test_fire_moves(layer) -> None:
    a = layer.patch(0.0)
    b = layer.patch(0.25 * FIRE_PERIOD)
    assert a != b, "пламя не движется"
    print("  пламя движется: кадры 0 и T/4 различаются")


def main() -> int:
    failed = 0
    base_surf = render_menu_surface(CANVAS, FIRE_HEARTH)
    pal = palette_rgb()
    base_rgba = base_surf.to_rgba(pal)
    layer = FireLayer(base_surf, pal)
    for name, fn in [
        ("phase_is_periodic", lambda: test_phase_is_periodic()),
        ("render_matches_oracle_and_canon", lambda: test_render_matches_oracle_and_canon()),
        ("layer_matches_oracle_frames", lambda: test_layer_matches_oracle_frames(base_rgba, layer)),
        ("full_render_matches_oracle", lambda: test_full_render_matches_oracle(base_rgba)),
        ("fire_moves", lambda: test_fire_moves(layer)),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
