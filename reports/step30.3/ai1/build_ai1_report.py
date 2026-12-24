"""Собирает reports/step30.3/ai1/REPORT_ai1.md из файлов пакета ИИ1 (после inspect_ai1.py). Файлы пакета не меняет."""
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "reports", "step30.3", "ai1")
PKG = os.path.join(REPO, "scene_ai2")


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
w("- **Расположение не то, что просил автор.** Автор просил `scene_ai1/`, файлы пришли в `scene_ai2/` — в каталоге, где уже лежит Python-пакет игры (`scene_ai2/*.py`, импортируется в `assets.py` и `camp.py`). Каталога `scene_ai1/` в ветке нет.")
w("- Конфликтов имён нет: все 114 файлов добавлены (`A`), ни один существующий файл не перезаписан (проверено `git diff --diff-filter=A f61e1f6 HEAD`).")
w("- **Структура манифеста не совпадает с раскладкой файлов.** Манифест ссылается на `scenes/…`, `tiles/…`, `objects/…`; файлы лежат плоско в `scene_ai2/` (`01-ash_outpost.png`, `01-ash_outpost-a.png` и т. д.). Все 42 PNG находятся по базовому имени, подпапок нет.")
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
w("## 8. Что не сделано\n")
w("- Ассеты в игру не подключены, код отрисовки не менялся (по указанию).")
w("- Расположение (`scene_ai2/` вместо `scene_ai1/`) и структура подпапок (манифест vs плоский каталог) — решение автора: перенести или оставить.")
w("- Алгоритм поля `checksum` неизвестен.")
with open(os.path.join(OUT, "REPORT_ai1.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(parts) + "\n")
print("written", sum(len(p) for p in parts))
