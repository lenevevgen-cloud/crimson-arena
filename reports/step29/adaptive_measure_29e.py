"""Шаг 29 E: замер синтеза стемов на старте уровня и эффективного RMS по интенсивности (образец шага 28)."""
import os, sys, time
sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
import numpy as np
import music as Mu
import sound as S

def rms(x):
    return float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))

worst = 0.0
for lvl in range(1, 11):
    Mu._STEM_CACHE.clear()
    t0 = time.perf_counter(); Mu._build_stems_mono(lvl); dt = (time.perf_counter() - t0) * 1000
    worst = max(worst, dt)
print(f"синтез стемов на уровень, 10 уровней: макс {worst:.0f} мс")

stems = Mu._build_stems_mono(6)
gate_sets = {
    "I=0.00 (pad)":          (1, 0, 0, 0),
    "I=0.20 (pad+bass)":     (1, 1, 0, 0),
    "I=0.40 (+drums)":       (1, 1, 1, 0),
    "I=0.70 (всё, босс)":    (1, 1, 1, 1),
}
master = 0.55  # мастер музыки по умолчанию
shot = S._shot(*S.SoundManager.SHOT_PARAMS["pistol"])
shot_eff = rms(shot) * 0.55 * 0.8  # выстрел пистолета: громкость SFX 0.55 × мастер 0.8 (как в шаге 28)
print(f"RMS выстрела пистолета (эффективный): {shot_eff:.4f}")
for label, g in gate_sets.items():
    mix = sum(stems[k] * float(v) for k, v in zip(Mu.STEM_NAMES, g)) * master
    print(f"{label:22s} RMS {rms(mix):.4f}  ({rms(mix)/shot_eff*100:.0f}% выстрела)  пик {float(np.max(np.abs(mix))):.3f}")
