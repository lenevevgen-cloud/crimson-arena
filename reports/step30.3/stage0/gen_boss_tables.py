"""Шаг 30.3, Этап 1: генерация таблицы боссов по двум фазам из BOSS_PROFILES (monsters.py).

Таблица не переписывается вручную: каждая ячейка берётся из профиля уровня.
Фаза 1 — HP > 50% (monsters.py:1000, phase == 1); фаза 2 — HP <= 50% (phase = 2).
Запуск из корня репозитория:
  SDL_VIDEODRIVER=dummy /tmp/venv_arena/bin/python reports/step30.3/stage0/gen_boss_tables.py
Вывод: markdown-таблица в stdout (сохраняется в boss_phase_table.md).
"""
import os
import sys

REPO = "/home/user/crimson-arena"
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from monsters import BOSS_PROFILES  # noqa: E402


def pool(t):
    # пул: тип каждого миньона выбирается random.choice из пула, с возвратом (monsters.py:1082-1087)
    return "/".join(t) if t else "—"


def fnum(x):
    return f"{x:g}"


def row_phase1(lvl, p):
    nova = "нет" if p.nova_count == 0 else f"{p.nova_count}, ф{p.nova_phase}, КД {fnum(p.nova_cd)}"
    charge = "нет" if p.charge_phase == 0 else f"ф{p.charge_phase}, КД {fnum(p.charge_cd)}"
    return (
        f"| {lvl} | {p.name} | {fnum(p.hp)} | {fnum(p.speed)} | {fnum(p.radius)} | {fnum(p.hue)} | "
        f"{p.fan_count_1} / {p.fan_spread:g}, КД {fnum(p.fan_cd_1)}, {fnum(p.fan_speed_1)} px/с, {fnum(p.fan_damage)} урон | "
        f"{nova} | {charge} | {p.summon_count_1}; {pool(p.summon_pool_1)}, КД {fnum(p.summon_cd_1)} |"
    )


def row_phase2(lvl, p):
    nova = "нет" if p.nova_count == 0 else f"{p.nova_count}, КД {fnum(p.nova_cd)}, {fnum(p.nova_speed)} px/с, {fnum(p.nova_damage)} урон"
    charge = "нет" if p.charge_phase == 0 else f"КД {fnum(p.charge_cd)}"
    return (
        f"| {lvl} | {p.fan_count_2} / {p.fan_spread:g}, КД {fnum(p.fan_cd_2)}, {fnum(p.fan_speed_2)} px/с | "
        f"{nova} | {charge} | {p.summon_count_2}; {pool(p.summon_pool_2)}, КД {fnum(p.summon_cd_2)} |"
    )


def main():
    out = []
    out.append("Таблица сгенерирована скриптом из BOSS_PROFILES (gen_boss_tables.py), вручную не правится.")
    out.append("")
    out.append("## Фаза 1 (HP > 50%)")
    out.append("")
    out.append("| Ур. | Имя | HP | скорость | радиус | hue | веер: кол-во / разброс, КД, скорость, урон | нова | рывок | призыв: миньонов за цикл, тип из пула, КД |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for lvl in sorted(BOSS_PROFILES):
        out.append(row_phase1(lvl, BOSS_PROFILES[lvl]))
    out.append("")
    out.append("## Фаза 2 (HP ≤ 50%)")
    out.append("")
    out.append("| Ур. | веер: кол-во / разброс, КД, скорость | нова | рывок | призыв: миньонов за цикл, тип из пула, КД |")
    out.append("|---|---|---|---|---|")
    for lvl in sorted(BOSS_PROFILES):
        out.append(row_phase2(lvl, BOSS_PROFILES[lvl]))
    text = "\n".join(out) + "\n"
    print(text)
    path = os.path.join(REPO, "reports", "step30.3", "stage0", "boss_phase_table.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    main()
