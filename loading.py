"""Окно загрузки (шаг 30.1, п.5).

Показывается один раз при холодном старте (пока ассеты не собраны в процессе), до меню:
  * прогресс — фактические шаги сборки (assets.AssetBuild), а не таймер;
  * кадр обновляется на границах шагов (не каждый кадр), между шагами — pygame.event.get();
  * фолбэки (запасной шрифт, PNG-кеш не записан) выводятся в окне строкой, а не молча;
  * ошибка шага — экран с сообщением и лог в reports/load_errors/, выход после нажатия клавиши/мыши/закрытия окна;
  * переход в меню — один полупрозрачный кадр (Game._present), без чёрного кадра.

Модуль не импортирует main (без циклов): размер логического кадра задан здесь же, как в main.py.
"""
import datetime
import logging
import os
import traceback
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

import pygame

import assets as assets_mod
import typography
from appdir import data_path

_log = logging.getLogger("crimson_arena.loading")

LOGICAL_W, LOGICAL_H = 1280, 720  # совпадает с SCREEN_W/SCREEN_H в main.py

# Палитра — та же, что в Кодексе и меню
BG = (14, 16, 22)
PANEL = (24, 28, 38)
BORDER = (75, 80, 95)
TITLE = (255, 210, 80)
TEXT = (235, 240, 250)
MUTED = (150, 160, 175)
BAR_BG = (34, 38, 50)
BAR_RED = (200, 50, 60)
BAR_HI = (235, 90, 90)
NOTE = (255, 210, 80)
ERR = (255, 130, 130)

PANEL_RECT = pygame.Rect(0, 0, 680, 300)
BAR_RECT = pygame.Rect(0, 0, 560, 22)
ERROR_DIR = data_path(os.path.join("reports", "load_errors"))  # из исходников — ./reports, в сборке — рядом с exe (appdir)


@dataclass
class LoadResult:
    ok: bool
    handoff: Optional[pygame.Surface] = None  # последний кадр окна: для одного полупрозрачного кадра перехода
    log_path: Optional[str] = None
    done_steps: int = 0
    frames: List[Tuple[int, str]] = field(default_factory=list)  # (done, label) каждого показанного кадра (для тестов)


def _wrap(font: pygame.font.Font, text: str, max_w: int) -> List[str]:
    """Перенос по словам без усечения (текст ошибки целиком — в логе, на экране — все строки)."""
    lines: List[str] = []
    line = ""
    for w in text.split(" "):
        test = (line + " " + w).strip()
        if font.size(test)[0] <= max_w:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


# Объекты, собранные окном загрузки для Game (звуки и музыка): Game забирает их через take_prebuilt
PREBUILT: dict = {}


def take_prebuilt(name: str, factory: Callable[[], object]) -> object:
    """Готовый объект из окна загрузки или, при тёплом старте, новый через factory."""
    obj = PREBUILT.pop(name, None)
    return obj if obj is not None else factory()


def default_build() -> assets_mod.AssetBuild:
    """Сборка для окна при холодном старте: ассеты + звуки + музыка (последняя — самый долгий шаг)."""
    build = assets_mod.AssetBuild()

    def sound() -> None:
        from sound import SoundManager
        PREBUILT["sound"] = SoundManager()

    def music_step() -> None:
        import music
        PREBUILT["music"] = music.MusicManager()

    build.add_step("Сборка звуков…", sound)
    build.add_step("Сборка музыки…", music_step)
    return build


def _make_fonts() -> dict:
    return {r: typography.make_font(r) for r in ("xl", "md", "sm", "xs")}


def draw_frame(surf: pygame.Surface, fonts: dict, done: int, total: int, label: str,
               notes: Sequence[str], error: Optional[Sequence[str]] = None) -> None:
    """Рисует кадр окна. done — сколько шагов уже выполнено; error — строки ошибки вместо полосы."""
    surf.fill(BG)
    panel = PANEL_RECT.copy()
    panel.center = (LOGICAL_W // 2, LOGICAL_H // 2)
    pygame.draw.rect(surf, PANEL, panel, border_radius=12)
    pygame.draw.rect(surf, BORDER, panel, 2, border_radius=12)

    title = fonts["xl"].render("CRIMSON ARENA", True, TITLE)
    surf.blit(title, (panel.centerx - title.get_width() // 2, panel.y + 24))
    sub = fonts["sm"].render("шутер на выживание", True, MUTED)
    surf.blit(sub, (panel.centerx - sub.get_width() // 2, panel.y + 92))

    if error is not None:
        y = panel.y + 130
        head = fonts["md"].render("Не удалось собрать ассеты", True, ERR)
        surf.blit(head, (panel.centerx - head.get_width() // 2, y))
        y += 34
        for line in error:
            t = fonts["sm"].render(line, True, TEXT)
            surf.blit(t, (panel.centerx - t.get_width() // 2, y))
            y += 22
        return

    bar = BAR_RECT.copy()
    bar.center = (panel.centerx, panel.y + 150)
    pygame.draw.rect(surf, BAR_BG, bar, border_radius=6)
    frac = 0.0 if total <= 0 else max(0.0, min(1.0, done / total))
    fill = bar.copy()
    fill.width = int(bar.width * frac)
    if fill.width > 0:
        pygame.draw.rect(surf, BAR_RED, fill, border_radius=6)
        pygame.draw.line(surf, BAR_HI, (fill.x + 6, fill.y + 3), (fill.right - 6, fill.y + 3), 2)
    pygame.draw.rect(surf, BORDER, bar, 2, border_radius=6)

    counter = fonts["xs"].render(f"{done} из {total}", True, MUTED)
    surf.blit(counter, (bar.centerx - counter.get_width() // 2, bar.bottom + 8))

    text = fonts["md"].render(label, True, TEXT)
    surf.blit(text, (panel.centerx - text.get_width() // 2, bar.bottom + 36))

    if notes:
        note = fonts["xs"].render(notes[-1], True, NOTE)
        surf.blit(note, (panel.centerx - note.get_width() // 2, panel.bottom - 40))


def _check_events() -> None:
    """Во время загрузки закрытие окна — чистый выход; остальные события не нужны."""
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            raise SystemExit(0)


def wait_for_key() -> None:
    """Экран ошибки ждёт решения пользователя (клавиша, клик или закрытие) — без мгновенного вылета."""
    while True:
        ev = pygame.event.wait()
        if ev.type == pygame.QUIT:
            raise SystemExit(1)
        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return


def write_error_log(step: str, exc: BaseException, notes: Sequence[str], log_dir: str) -> Optional[str]:
    """Пишет лог ошибки сборки в reports/load_errors/. Возвращает путь или None, если записать не удалось."""
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(log_dir, f"load_error_{stamp}.log")
    try:
        os.makedirs(log_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f"шаг сборки: {step}\n")
            fh.write(f"ошибка: {type(exc).__name__}: {exc}\n")
            fh.write("фолбэки до ошибки:\n")
            for n in notes:
                fh.write(f"  - {n}\n")
            fh.write("\ntraceback:\n")
            fh.write("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
        return path
    except OSError:
        return None


def run_loading(screen: pygame.Surface, *,
                build: Optional[assets_mod.AssetBuild] = None,
                log_dir: Optional[str] = None,
                wait: Callable[[], None] = wait_for_key,
                show: Optional[Callable[[pygame.Surface], None]] = None) -> LoadResult:
    """Пошаговая сборка ассетов с окном. Успех — ассеты кладутся в кеш assets (generate_all_assets их возьмёт).

    Ошибка шага: показывается экран ошибки, пишется лог, затем wait() и результат ok=False (Game выходит с кодом 1).
    """
    build = build or default_build()
    fonts = _make_fonts()
    total = build.total
    result = LoadResult(ok=False)

    def present(done: int, label: str, error: Optional[Sequence[str]] = None) -> None:
        draw_frame(screen, fonts, done, total, label, build.notes, error=error)
        if show is not None:
            show(screen)  # вывод на дисплей с раскладкой полного экрана (зам. 1): без него — чёрный экран
        else:
            pygame.display.flip()
        result.frames.append((done, label))

    present(0, build.label(0))  # окно видно сразу, до первого шага
    while not build.done():
        _check_events()
        label = build.label(build.index)
        try:
            build.run_next()
        except assets_mod.AssetStepError as err:
            return _fail(result, present, err.step, err.cause, build, log_dir, wait, screen)
        except Exception as exc:  # непредвиденная ошибка вне шага — тоже на экран, не тихо
            return _fail(result, present, label, exc, build, log_dir, wait, screen)
        result.done_steps = build.index
        if not build.done():
            present(build.index, build.label(build.index))
    present(total, "Готово")
    store = build.result()
    assets_mod.store_built_assets(store)
    result.ok = True
    result.handoff = screen.copy()
    _log.info("ассеты собраны: %d шагов, фолбэки: %s", total, "; ".join(build.notes) or "нет")
    return result


def _fail(result: LoadResult, present, step: str, exc: BaseException, build, log_dir, wait, screen) -> LoadResult:
    fonts = _make_fonts()
    log_path = write_error_log(step, exc, build.notes, log_dir or ERROR_DIR)
    _log.error("сборка ассетов упала на шаге «%s»: %s (лог: %s)", step, exc, log_path or "не записан")
    lines = _wrap(fonts["sm"], f"{step} {type(exc).__name__}: {exc}", 600)[:4]
    lines.append(f"Лог: {log_path}" if log_path else "Лог записать не удалось")
    lines.append("Нажмите любую клавишу или кликните, чтобы закрыть")
    present(build.index, step, error=lines)
    result.log_path = log_path
    result.done_steps = build.index
    result.handoff = None
    wait()
    return result
