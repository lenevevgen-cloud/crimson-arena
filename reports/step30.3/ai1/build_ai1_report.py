"""Собирает reports/step30.3/ai1/REPORT_ai1.md из файлов пакета ИИ1 (после inspect_ai1.py). Файлы пакета не меняет."""
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "reports", "step30.3", "ai1")
PKG = os.path.join(REPO, "scene_ai1")  # после переноса (коммит dde5b23)


def rd(p):
    return open(p, encoding="utf-8").read()


inv_lines = [l for l in rd(os.path.join(OUT, "inventory_ai1.txt")).splitlines() if not l.startswith("#")]
manifest_text = rd(os.path.join(PKG, "manifest.json"))
manifest = json.loads(manifest_text)
summary = json.load(open(os.path.join(OUT, "summary_ai1.json"), encoding="utf-8"))
hex_lines = [l for l in rd(os.path.join(OUT, "hex_ai1.txt")).splitlines() if not l.startswith("#")]
colors_files = sorted(f for f in os.listdir(PKG) if f.endswith(".colors.txt"))

parts = []
w = parts.append
w("# Пакет ИИ1 «Пепельная арена», фаза 1: загрузка, целостность, отчёт\n")
w("## 1. Источник и расположение\n")
w("- Пакет не скачивался по ссылке Яндекс.Диска: из песочницы Яндекс.Диск недоступен (api и страница не отвечают, HTTP 000, код 35). Автор загрузил файлы вручную через веб-интерфейс GitHub.")
w("- Коммиты загрузки на ветке: `0487219`, `8644184` («Add files via upload»). Базовый коммит для сравнения: `f61e1f6`.")
w("- Исходно файлы пришли в `scene_ai2/` (каталог Python-пакета игры), а не в `scene_ai1/`, как просил автор. Перенесено решением автора, см. раздел 8.")
w("- Конфликтов имён нет: все 114 файлов добавлены (`A`), ни один существующий файл не перезаписан (проверено `git diff --diff-filter=A f61e1f6 HEAD`).")
w("- Исходно манифест ссылался на `scenes/…`, `tiles/…`, `objects/…`, а файлы лежали плоско. Исправлено переносом (раздел 8).")
w("- Файлы в игру не подключены: `manifest.json` и `.colors.txt` не читаются ни одним `.py`-модулем; код отрисовки не менялся.\n")
w("## 2. Целостность\n")
w(f"- Новых файлов: **{summary['files_added']}** (42 PNG, 42 `.colors.txt`, `manifest.json`, `color-audit.json`, `README.md`, `Пепельная_арена_документ_фазы_1.md` и исходники TS-проекта).")
w("- Полный список с SHA-256 и размерами — `reports/step30.3/ai1/inventory_ai1.txt` (сравнивать при пересоздании песочницы).")
w("- Поле `checksum` в манифесте (например, `6d7d0c16` для `01-ash_outpost`) **не совпадает** с md5, sha1, sha256, crc32 или adler32 файла. Его алгоритм неизвестен; по нему целостность не проверяется.")
w("- Поле `deterministic` у всех 42 записей — `true`; `offPalette`, `blackPixels`, `goldPixels` — 0 во всех записях (сумма по манифесту).\n")
w("## 3. Дерево файлов (новые, из коммитов загрузки)\n")
w("```")
w("scene_ai2/")
for line in inv_lines:
    parts_ = line.split(None, 2)
    w("  " + parts_[2].replace("scene_ai2/", "", 1) if len(parts_) == 3 else "  " + line)
w("```\n")
w("## 4. Сводка манифеста\n")
w(f"- Проект: «{manifest['project']}», фаза {manifest['phase']}.")
w(f"- Записей в `assets`: {summary['assets_total']} — тайлы {summary['assets_by_kind']['tiles']}, сцены {summary['assets_by_kind']['scenes']}, объекты {summary['assets_by_kind']['objects']}.")
w(f"- Глобальный список `colors` в манифесте: {summary['colors_in_manifest']} записей.")
w(f"- Уникальных hex по всем `.colors.txt` и манифесту: {summary['unique_hex']}.\n")
w("### Темы и сцены\n")
w("| № | Сцена (файл) | Тема |")
w("|---|---|---|")
for s in summary["scenes"]:
    base = os.path.basename(s)[:-4]
    theme = base.split("-", 1)[1]
    w(f"| {base.split('-')[0]} | {base}.png | {theme} |")
w("")
w("Пять сцен `ash_*` новые (концепция «Пепельная арена»). Тема `lab`, `dock`, `wasteland`, `crypt`, `throne` совпадает с именами тем игры (`theme_for_level`); `default` в пакете нет.\n")
w("## 5. Hex-цвета (все встречающиеся)\n")
w("```")
for l in hex_lines:
    w(l)
w("```\n")
w("## 6. Полный текст `manifest.json`\n")
w("```json")
w(manifest_text.rstrip())
w("```\n")
w(f"## 7. Полный текст `.colors.txt` ({len(colors_files)} файлов)\n")
for f in colors_files:
    w(f"### {f}\n")
    w("```")
    w(rd(os.path.join(PKG, f)).rstrip())
    w("```\n")
w("## 8. Перенос (решение автора)\n")
w("- Все 114 файлов перенесены `git mv` из `scene_ai2/` в `scene_ai1/` (коммит `dde5b23`, отдельно от отчёта). Python-пакет `scene_ai2/*.py` не тронут; `import scene_ai2` работает.")
w("- PNG по путям манифеста: `scenes/` (10), `tiles/` (30), `objects/` (2). Остальные файлы — в корне `scene_ai1/`.")
w("- SHA-256 и размеры всех 114 файлов на новых местах совпадают с `inventory_ai1.txt` (проверено по basename). Скрипты: `relocate_ai1.py dry|move`.")
w("- Инвентарь `inventory_ai1.txt` сохраняет старые пути `scene_ai2/…` как исторические.\n")
w("## 9. Файлы, на которые манифест НЕ ссылается\n")
w("Манифест ссылается на 42 PNG (`assets`). Остальные 72 файла: 42 `.colors.txt` (по одному на каждый PNG; манифест их не перечисляет, README называет их контрольными списками) и 30 прочих. Дублей PNG по SHA-256 нет.\n")
w("| Файл | Предполагаемая роль |")
w("|---|---|")
for row in [
 ("manifest.json", "манифест ассетов (сам не ссылается на себя)"),
 ("color-audit.json", "аудит цветов: вне палитры, чёрный, gold по сценам"),
 ("README.md", "описание пакета фазы 1"),
 ("Пепельная_арена_документ_фазы_1.md", "документ фазы 1: формулы, правила, однострочные счётчики"),
 ("package.json, package-lock.json, tsconfig.json, vite.config.ts", "сборка TS/Vite-проекта"),
 ("index.html, index.css, refinements.css, favicon.svg", "оболочка страницы и стили"),
 ("main.tsx, App.tsx, ui.tsx, PixelCanvas.tsx, SceneWorkspace.tsx, ProjectPages.tsx", "интерфейс редактора сцен"),
 ("engine.ts, project.ts, document.ts, export.ts, assets.ts, cn.ts", "движок, проект, документ, экспорт; cn — утилита классов"),
 ("generate-assets.ts", "скрипт генерации PNG (вероятный источник ассетов)"),
 ("test-browser.mjs", "браузерный тест"),
 ("ibm-plex-mono.ttf, manrope-bold.ttf, manrope-regular.ttf, manrope-semibold.ttf", "шрифты интерфейса редактора, не ассеты сцен"),
]:
    w(f"| {row[0]} | {row[1]} |")
w("")
w("Варианты `-a/-b/-c` — не дубли: это три тайла на тему, все три перечислены в манифесте (`tiles/`).\n")
w("Расхождение манифеста и файлов цветов: в `manifest.colors` 109 hex, в `.colors.txt` тоже 109, но 7 не совпадают в обе стороны. Список: `manifest_vs_files_ai1.txt`.\n")
w("В поле `mix` манифеста используются имена палитры ИИ2 (`darkest`, `steel`, `steelLight`, `orange`, `orangeLight`, `cyan`, `gold`), а не коды ui2 (P00–P11, M01–M14). Из 109 hex в ядре ui2 только 3 (#1c1f2e, #e2653f, #9fd8f0 — P01, P08, P09).\n")
w("## 10. Hex по сценам и темам\n")
w("```")
w(open(os.path.join(OUT, "hex_by_scene_ai1.txt"), encoding="utf-8").read().rstrip())
w("```\n")
w("## 11. Что не сделано\n")
w("- Ассеты в игру не подключены, код отрисовки не менялся (по указанию).")
w("- Расхождение манифеста и файлов цветов (7 hex) — решение автора.")
w("- Алгоритм поля `checksum` неизвестен.")
with open(os.path.join(OUT, "REPORT_ai1.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(parts) + "\n")
print("written", sum(len(p) for p in parts))
