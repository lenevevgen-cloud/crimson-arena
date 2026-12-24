# Пакет ИИ1 «Пепельная арена», фаза 1: загрузка, целостность, отчёт

## 1. Источник и расположение

- Пакет не скачивался по ссылке Яндекс.Диска: из песочницы Яндекс.Диск недоступен (api и страница не отвечают, HTTP 000, код 35). Автор загрузил файлы вручную через веб-интерфейс GitHub.
- Коммиты загрузки на ветке: `0487219`, `8644184` («Add files via upload»). Базовый коммит для сравнения: `f61e1f6`.
- Исходно файлы пришли в `scene_ai2/` (каталог Python-пакета игры), а не в `scene_ai1/`, как просил автор. Перенесено решением автора, см. раздел 8.
- Конфликтов имён нет: все 114 файлов добавлены (`A`), ни один существующий файл не перезаписан (проверено `git diff --diff-filter=A f61e1f6 HEAD`).
- Исходно манифест ссылался на `scenes/…`, `tiles/…`, `objects/…`, а файлы лежали плоско. Исправлено переносом (раздел 8).
- Файлы в игру не подключены: `manifest.json` и `.colors.txt` не читаются ни одним `.py`-модулем; код отрисовки не менялся.

## 2. Целостность

- Новых файлов: **114** (42 PNG, 42 `.colors.txt`, `manifest.json`, `color-audit.json`, `README.md`, `Пепельная_арена_документ_фазы_1.md` и исходники TS-проекта).
- Полный список с SHA-256 и размерами — `reports/step30.3/ai1/inventory_ai1.txt` (сравнивать при пересоздании песочницы).
- Поле `checksum` в манифесте (например, `6d7d0c16` для `01-ash_outpost`) **не совпадает** с md5, sha1, sha256, crc32 или adler32 файла. Его алгоритм неизвестен; по нему целостность не проверяется.
- Поле `deterministic` у всех 42 записей — `true`; `offPalette`, `blackPixels`, `goldPixels` — 0 во всех записях (сумма по манифесту).

## 3. Дерево файлов (новые, из коммитов загрузки)

```
scene_ai2/
  01-ash_outpost-a.colors.txt
  01-ash_outpost-a.png
  01-ash_outpost-b.colors.txt
  01-ash_outpost-b.png
  01-ash_outpost-c.colors.txt
  01-ash_outpost-c.png
  01-ash_outpost.colors.txt
  01-ash_outpost.png
  02-ash_depot-a.colors.txt
  02-ash_depot-a.png
  02-ash_depot-b.colors.txt
  02-ash_depot-b.png
  02-ash_depot-c.colors.txt
  02-ash_depot-c.png
  02-ash_depot.colors.txt
  02-ash_depot.png
  03-ash_reactor-a.colors.txt
  03-ash_reactor-a.png
  03-ash_reactor-b.colors.txt
  03-ash_reactor-b.png
  03-ash_reactor-c.colors.txt
  03-ash_reactor-c.png
  03-ash_reactor.colors.txt
  03-ash_reactor.png
  04-ash_yard-a.colors.txt
  04-ash_yard-a.png
  04-ash_yard-b.colors.txt
  04-ash_yard-b.png
  04-ash_yard-c.colors.txt
  04-ash_yard-c.png
  04-ash_yard.colors.txt
  04-ash_yard.png
  05-ash_lair-a.colors.txt
  05-ash_lair-a.png
  05-ash_lair-b.colors.txt
  05-ash_lair-b.png
  05-ash_lair-c.colors.txt
  05-ash_lair-c.png
  05-ash_lair.colors.txt
  05-ash_lair.png
  06-lab-a.colors.txt
  06-lab-a.png
  06-lab-b.colors.txt
  06-lab-b.png
  06-lab-c.colors.txt
  06-lab-c.png
  06-lab.colors.txt
  06-lab.png
  07-dock-a.colors.txt
  07-dock-a.png
  07-dock-b.colors.txt
  07-dock-b.png
  07-dock-c.colors.txt
  07-dock-c.png
  07-dock.colors.txt
  07-dock.png
  08-wasteland-a.colors.txt
  08-wasteland-a.png
  08-wasteland-b.colors.txt
  08-wasteland-b.png
  08-wasteland-c.colors.txt
  08-wasteland-c.png
  08-wasteland.colors.txt
  08-wasteland.png
  09-crypt-a.colors.txt
  09-crypt-a.png
  09-crypt-b.colors.txt
  09-crypt-b.png
  09-crypt-c.colors.txt
  09-crypt-c.png
  09-crypt.colors.txt
  09-crypt.png
  10-throne-a.colors.txt
  10-throne-a.png
  10-throne-b.colors.txt
  10-throne-b.png
  10-throne-c.colors.txt
  10-throne-c.png
  10-throne.colors.txt
  10-throne.png
  App.tsx
  PixelCanvas.tsx
  ProjectPages.tsx
  README.md
  SceneWorkspace.tsx
  all-objects.colors.txt
  all-objects.png
  assets.ts
  cn.ts
  color-audit.json
  document.ts
  engine.ts
  export.ts
  favicon.svg
  generate-assets.ts
  ibm-plex-mono.ttf
  index.css
  index.html
  main.tsx
  manifest.json
  manrope-bold.ttf
  manrope-regular.ttf
  manrope-semibold.ttf
  package-lock.json
  package.json
  project.ts
  refinements.css
  silhouettes.colors.txt
  silhouettes.png
  test-browser.mjs
  tsconfig.json
  ui.tsx
  vite.config.ts
  Пепельная_арена_документ_фазы_1.md
```

## 4. Сводка манифеста

- Проект: «Пепельная арена», фаза 1.
- Записей в `assets`: 42 — тайлы 30, сцены 10, объекты 2.
- Глобальный список `colors` в манифесте: 109 записей.
- Уникальных hex по всем `.colors.txt` и манифесту: 116.

### Темы и сцены

| № | Сцена (файл) | Тема |
|---|---|---|
| 01 | 01-ash_outpost.png | ash_outpost |
| 02 | 02-ash_depot.png | ash_depot |
| 03 | 03-ash_reactor.png | ash_reactor |
| 04 | 04-ash_yard.png | ash_yard |
| 05 | 05-ash_lair.png | ash_lair |
| 06 | 06-lab.png | lab |
| 07 | 07-dock.png | dock |
| 08 | 08-wasteland.png | wasteland |
| 09 | 09-crypt.png | crypt |
| 10 | 10-throne.png | throne |

Пять сцен `ash_*` новые (концепция «Пепельная арена»). Тема `lab`, `dock`, `wasteland`, `crypt`, `throne` совпадает с именами тем игры (`theme_for_level`); `default` в пакете нет.

## 5. Hex-цвета (все встречающиеся)

```
```

## 6. Полный текст `manifest.json`

```json
{
  "project": "Пепельная арена",
  "phase": 1,
  "assets": [
    {
      "path": "scenes/01-ash_outpost.png",
      "label": "Застава · эскиз сцены",
      "seed": "0xA51001",
      "checksum": "6d7d0c16",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#293048:119529 #1c1f2e:54386 #212638:8541 #394468:8363 #2d3551:7848 #22273b:7506 #303957:5829 #222639:4866 #3e4b74:3704 #42507b:1610 #485577:1556 #39456a:1406 #57699a:1326 #6988b0:1122 #3a435f:1072 #4b5c8d:756 #424d6c:738 #303956:229 #475c6e:13",
      "width": 640,
      "height": 360,
      "colors": 19
    },
    {
      "path": "scenes/02-ash_depot.png",
      "label": "Склад · эскиз сцены",
      "seed": "0xA51002",
      "checksum": "015e8df8",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#2b324c:87588 #1c1f2e:56555 #23283c:18994 #323b5a:18031 #43527e:10007 #394468:8363 #22273b:7506 #23293d:7246 #2f3855:3343 #404e78:2529 #39456a:2163 #4d5e8f:1630 #485577:1556 #57699a:1372 #3c4663:1322 #323c5b:725 #6988b0:601 #444f6f:426 #475c6e:394 #222639:49",
      "width": 640,
      "height": 360,
      "colors": 20
    },
    {
      "path": "scenes/03-ash_reactor.png",
      "label": "Реакторная · эскиз сцены",
      "seed": "0xA51003",
      "checksum": "9441b8a9",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#3a476c:106942 #1c1f2e:57145 #54638a:8911 #333e5e:8444 #394468:8356 #333d5d:7737 #22273b:7498 #42507b:6258 #505e84:6129 #3f4d75:3175 #43517d:2910 #485577:1841 #5e709b:1813 #57699a:1523 #6988b0:1174 #4f5d82:299 #55648c:180 #222639:43 #475c6e:13 #3e4b73:6 #9fd8f0:3",
      "width": 640,
      "height": 360,
      "colors": 21
    },
    {
      "path": "scenes/04-ash_yard.png",
      "label": "Кровавый двор · эскиз сцены",
      "seed": "0xA51004",
      "checksum": "426340d9",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#382930:120627 #1c1f2e:56931 #3c4970:11294 #394468:8362 #22273b:7494 #3f4d76:7331 #3c3335:4166 #26222f:3758 #354062:2830 #485577:1556 #495989:1545 #57699a:1357 #3e3435:1175 #6988b0:604 #475c6e:555 #462e32:392 #4d3d39:248 #5c463c:114 #222639:61",
      "width": 640,
      "height": 360,
      "colors": 19
    },
    {
      "path": "scenes/05-ash_lair.png",
      "label": "Логово Владыки · эскиз сцены",
      "seed": "0xA51005",
      "checksum": "6e488572",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#22273a:131963 #1c1f2e:58787 #394468:8363 #22273b:7506 #384366:6313 #272d44:4546 #3b476d:4402 #485577:1556 #313b59:1423 #57699a:1405 #6988b0:1190 #293049:986 #323a52:949 #44537f:788 #3b4461:100 #222639:43 #e2653f:39 #f2a25c:28 #475c6e:13",
      "width": 640,
      "height": 360,
      "colors": 19
    },
    {
      "path": "scenes/06-lab.png",
      "label": "Лаборатория · эскиз сцены",
      "seed": "0xA51006",
      "checksum": "4cc081ba",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4d5b7f:111154 #1c1f2e:57478 #6375a3:11811 #394468:8362 #455172:7626 #22273b:7480 #5f719c:5611 #55648c:4512 #465273:3761 #536188:3280 #546596:2990 #6a7eaf:1980 #485577:1556 #57699a:1408 #6988b0:927 #56668e:217 #5d6e99:77 #6679a8:74 #222639:52 #9fd8f0:31 #475c6e:13",
      "width": 640,
      "height": 360,
      "colors": 21
    },
    {
      "path": "scenes/07-dock.png",
      "label": "Затопленный док · эскиз сцены",
      "seed": "0xA51007",
      "checksum": "33fc3812",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#342730:84079 #1c1f2e:57091 #20202e:26078 #3a3134:17256 #3d4a72:13104 #394468:8363 #22273b:7491 #333e5e:3897 #383034:3582 #3a466b:3384 #465684:2117 #485577:1556 #57699a:1300 #6988b0:865 #402c31:72 #56423a:65 #222639:49 #493b38:38 #475c6e:13",
      "width": 640,
      "height": 360,
      "colors": 19
    },
    {
      "path": "scenes/08-wasteland.png",
      "label": "Пустошь · эскиз сцены",
      "seed": "0xA51008",
      "checksum": "067bfa54",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#58443b:122861 #1c1f2e:56265 #55648c:12646 #394468:8363 #22273b:7506 #4b3c38:5509 #60493d:3285 #44537f:2797 #515f85:2614 #5f719c:2200 #674d3e:1780 #485577:1556 #57699a:1251 #6988b0:605 #475c6e:587 #634a3d:300 #6f5240:198 #222639:41 #855f45:36",
      "width": 640,
      "height": 360,
      "colors": 19
    },
    {
      "path": "scenes/09-crypt.png",
      "label": "Криптохрам · эскиз сцены",
      "seed": "0xA51009",
      "checksum": "a48956c0",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#23293d:109498 #1c1f2e:65492 #39456a:11262 #394468:8362 #22273b:7479 #3c4970:7366 #2b324c:4734 #282f46:3198 #1c202f:2986 #333d5d:2819 #485577:1556 #455583:1554 #57699a:1378 #343c55:1287 #6988b0:605 #475c6e:502 #3c4663:280 #222639:42",
      "width": 640,
      "height": 360,
      "colors": 18
    },
    {
      "path": "scenes/10-throne.png",
      "label": "Тронный зал · эскиз сцены",
      "seed": "0xA5100A",
      "checksum": "d9527a19",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4a2f32:100720 #1c1f2e:57632 #485577:15853 #362830:11231 #394468:8363 #382930:7517 #22273b:7506 #513233:5828 #5d3634:4407 #445070:2816 #394569:2794 #536188:2367 #57699a:1335 #6988b0:1191 #402c31:397 #442d31:178 #674d3e:108 #4f3e39:88 #222639:56 #475c6e:13",
      "width": 640,
      "height": 360,
      "colors": 20
    },
    {
      "path": "tiles/01-ash_outpost-a.png",
      "label": "Застава · Ровные плиты",
      "seed": "0xA51001",
      "checksum": "51196125",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#293048:59272 #212638:4028 #303957:1916 #2d3551:256 #222639:64",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/01-ash_outpost-b.png",
      "label": "Застава · Сдвинутый шов",
      "seed": "0xA51001",
      "checksum": "42b81565",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#293048:59904 #212638:3256 #303957:1912 #2d3551:288 #222639:176",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/01-ash_outpost-c.png",
      "label": "Застава · Крупные секции",
      "seed": "0xA51001",
      "checksum": "d0fbe02d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#293048:60180 #212638:3016 #303957:1980 #2d3551:264 #222639:96",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/02-ash_depot-a.png",
      "label": "Склад · Продольный настил",
      "seed": "0xA51002",
      "checksum": "18e9f40d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#2b324c:45232 #23283c:9668 #323b5a:8416 #23293d:1980 #2f3855:240",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/02-ash_depot-b.png",
      "label": "Склад · Вразбежку",
      "seed": "0xA51002",
      "checksum": "034ecd7d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#2b324c:45352 #23283c:9628 #323b5a:8416 #23293d:1900 #2f3855:240",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/02-ash_depot-c.png",
      "label": "Склад · Поперечные секции",
      "seed": "0xA51002",
      "checksum": "84982c35",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#2b324c:45176 #23283c:9688 #323b5a:8436 #23293d:1996 #2f3855:240",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/03-ash_reactor-a.png",
      "label": "Реакторная · Панельная сетка",
      "seed": "0xA51003",
      "checksum": "e9e834f5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#3a476c:56136 #333d5d:4024 #42507b:2776 #333e5e:2512 #3f4d75:88",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/03-ash_reactor-b.png",
      "label": "Реакторная · Сервисные ряды",
      "seed": "0xA51003",
      "checksum": "9158a18d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#3a476c:50572 #333d5d:6008 #42507b:4888 #333e5e:3980 #3f4d75:88",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/03-ash_reactor-c.png",
      "label": "Реакторная · Секции ядра",
      "seed": "0xA51003",
      "checksum": "d37e2365",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#3a476c:58748 #333d5d:3028 #42507b:2416 #333e5e:1256 #3f4d75:88",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/04-ash_yard-a.png",
      "label": "Кровавый двор · Утоптанная земля",
      "seed": "0xA51004",
      "checksum": "eec8ccad",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#382930:64524 #3c3335:792 #26222f:220",
      "width": 256,
      "height": 256,
      "colors": 3
    },
    {
      "path": "tiles/04-ash_yard-b.png",
      "label": "Кровавый двор · Пожарный след",
      "seed": "0xA51004",
      "checksum": "ca2c1b45",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#382930:64144 #3c3335:784 #26222f:608",
      "width": 256,
      "height": 256,
      "colors": 3
    },
    {
      "path": "tiles/04-ash_yard-c.png",
      "label": "Кровавый двор · Разбитая кладка",
      "seed": "0xA51004",
      "checksum": "80983035",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#382930:61664 #3e3435:1904 #26222f:1216 #3c3335:752",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/05-ash_lair-a.png",
      "label": "Логово Владыки · Спекшийся пепел",
      "seed": "0xA51005",
      "checksum": "cac3d9f5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#22273a:64524 #272d44:792 #1c1f2e:220",
      "width": 256,
      "height": 256,
      "colors": 3
    },
    {
      "path": "tiles/05-ash_lair-b.png",
      "label": "Логово Владыки · Следы жаровни",
      "seed": "0xA51005",
      "checksum": "441bf8f5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#22273a:64132 #272d44:792 #1c1f2e:612",
      "width": 256,
      "height": 256,
      "colors": 3
    },
    {
      "path": "tiles/05-ash_lair-c.png",
      "label": "Логово Владыки · Каменное основание",
      "seed": "0xA51005",
      "checksum": "ef66999d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#22273a:61004 #293049:2324 #1c1f2e:1444 #272d44:764",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/06-lab-a.png",
      "label": "Лаборатория · Чистые панели",
      "seed": "0xA51006",
      "checksum": "1df9cc4d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4d5b7f:59260 #455172:4020 #55648c:1912 #465273:256 #536188:88",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/06-lab-b.png",
      "label": "Лаборатория · Лабораторный модуль",
      "seed": "0xA51006",
      "checksum": "7c01e63d",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4d5b7f:55084 #455172:6012 #55648c:3840 #465273:512 #536188:88",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/06-lab-c.png",
      "label": "Лаборатория · Пыль на стали",
      "seed": "0xA51006",
      "checksum": "1d0d66bd",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4d5b7f:60300 #455172:3036 #55648c:1984 #465273:128 #536188:88",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/07-dock-a.png",
      "label": "Затопленный док · Причальный настил",
      "seed": "0xA51007",
      "checksum": "0e05d1b5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#342730:45304 #20202e:11592 #3a3134:8404 #383034:236",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/07-dock-b.png",
      "label": "Затопленный док · Поперечные швы",
      "seed": "0xA51007",
      "checksum": "fb7657a5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#342730:52232 #20202e:8848 #3a3134:4216 #383034:240",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/07-dock-c.png",
      "label": "Затопленный док · Влажные секции",
      "seed": "0xA51007",
      "checksum": "a15f22fd",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#342730:45212 #20202e:11668 #3a3134:8416 #383034:240",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/08-wasteland-a.png",
      "label": "Пустошь · Песчаные гребни",
      "seed": "0xA51008",
      "checksum": "62e4f2b5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#58443b:64532 #4b3c38:504 #674d3e:260 #60493d:240",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/08-wasteland-b.png",
      "label": "Пустошь · След ветра",
      "seed": "0xA51008",
      "checksum": "d1622765",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#58443b:64484 #4b3c38:568 #674d3e:248 #60493d:236",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/08-wasteland-c.png",
      "label": "Пустошь · Плотные участки",
      "seed": "0xA51008",
      "checksum": "e3c68ea5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#58443b:40544 #60493d:24488 #4b3c38:324 #674d3e:180",
      "width": 256,
      "height": 256,
      "colors": 4
    },
    {
      "path": "tiles/09-crypt-a.png",
      "label": "Криптохрам · Плиты крипты",
      "seed": "0xA51009",
      "checksum": "a5ed32d5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#23293d:59188 #1c1f2e:4020 #2b324c:1908 #282f46:276 #1c202f:144",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/09-crypt-b.png",
      "label": "Криптохрам · Кладка вразбежку",
      "seed": "0xA51009",
      "checksum": "6aca7f25",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#23293d:59844 #1c1f2e:3244 #2b324c:1920 #282f46:304 #1c202f:224",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/09-crypt-c.png",
      "label": "Криптохрам · Стёртые флаги",
      "seed": "0xA51009",
      "checksum": "56801985",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#23293d:60244 #1c1f2e:3032 #2b324c:1980 #282f46:248 #1c202f:32",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/10-throne-a.png",
      "label": "Тронный зал · Церемониальные плиты",
      "seed": "0xA5100A",
      "checksum": "1fa261dd",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4a2f32:55544 #382930:4020 #362830:3800 #5d3634:1908 #513233:264",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/10-throne-b.png",
      "label": "Тронный зал · Поперечная кладка",
      "seed": "0xA5100A",
      "checksum": "3c509ea5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4a2f32:59916 #382930:3260 #5d3634:1912 #513233:288 #362830:160",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "tiles/10-throne-c.png",
      "label": "Тронный зал · Круг у трона",
      "seed": "0xA5100A",
      "checksum": "3734d6f5",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#4a2f32:60220 #382930:3020 #5d3634:1976 #513233:256 #362830:64",
      "width": 256,
      "height": 256,
      "colors": 5
    },
    {
      "path": "objects/all-objects.png",
      "label": "Все 40 объектов: крупно, мелко и силуэт",
      "seed": "0xA51000 / 10 фиксированных сидов",
      "checksum": "bfa22907",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#212638:1221959 #1c1f2e:264222 #6b7fb0:66329 #5c6fa0:14475 #7693be:12031 #3c4663:4165 #4b3c38:3775 #222639:3760 #343c55:3325 #323a52:2130 #323c5b:2115 #303957:2010 #20202e:1970 #56668e:1875 #26222f:1860 #42507b:1710 #3a435f:1640 #5d6e99:1625 #462e32:1610 #333e5e:1480 #424d6c:1410 #56423a:1330 #444f6f:1290 #4d3d39:1120 #402c31:1090 #634a3d:1090 #6679a8:1080 #3e3435:990 #485577:950 #2b324c:885 #6f5240:880 #4f5d82:835 #55648c:730 #3f4d75:710 #493b38:520 #3a3134:450 #293049:380 #9fd8f0:360 #303956:340 #23293d:330 #5c463c:290 #3b4461:260 #674d3e:230 #383034:200 #e2653f:189 #855f45:180 #60493d:170 #f2a25c:135 #323b5a:110 #536188:100 #2d3551:50 #3e4b73:30 #1c202f:20",
      "width": 1040,
      "height": 1570,
      "colors": 53
    },
    {
      "path": "objects/silhouettes.png",
      "label": "40 силуэтов одной заливкой",
      "seed": "0xA51000 / 10 фиксированных сидов",
      "checksum": "8cfdd042",
      "deterministic": true,
      "offPalette": 0,
      "blackPixels": 0,
      "goldPixels": 0,
      "oneLine": "#212638:1022633 #1c1f2e:383666 #6b7fb0:109991 #7895c0:10505 #5c6fa0:2005",
      "width": 1040,
      "height": 1470,
      "colors": 5
    }
  ],
  "colors": [
    {
      "hex": "#1c1f2e",
      "rgb": [
        28,
        31,
        46
      ],
      "mix": {
        "a": "darkest",
        "b": "darkest",
        "t": 0
      }
    },
    {
      "hex": "#4a5b8c",
      "rgb": [
        74,
        91,
        140
      ],
      "mix": {
        "a": "steel",
        "b": "steel",
        "t": 0
      }
    },
    {
      "hex": "#6b7fb0",
      "rgb": [
        107,
        127,
        176
      ],
      "mix": {
        "a": "steelLight",
        "b": "steelLight",
        "t": 0
      }
    },
    {
      "hex": "#e2653f",
      "rgb": [
        226,
        101,
        63
      ],
      "mix": {
        "a": "orange",
        "b": "orange",
        "t": 0
      }
    },
    {
      "hex": "#f2a25c",
      "rgb": [
        242,
        162,
        92
      ],
      "mix": {
        "a": "orangeLight",
        "b": "orangeLight",
        "t": 0
      }
    },
    {
      "hex": "#9fd8f0",
      "rgb": [
        159,
        216,
        240
      ],
      "mix": {
        "a": "cyan",
        "b": "cyan",
        "t": 0
      }
    },
    {
      "hex": "#d4a437",
      "rgb": [
        212,
        164,
        55
      ],
      "mix": {
        "a": "gold",
        "b": "gold",
        "t": 0
      }
    },
    {
      "hex": "#42507b",
      "rgb": [
        66,
        80,
        123
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.82
      }
    },
    {
      "hex": "#4b5c8d",
      "rgb": [
        75,
        92,
        141
      ],
      "mix": {
        "a": "steel",
        "b": "steelLight",
        "t": 0.02
      }
    },
    {
      "hex": "#39456a",
      "rgb": [
        57,
        69,
        106
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.64
      }
    },
    {
      "hex": "#3a435f",
      "rgb": [
        58,
        67,
        95
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.38
      }
    },
    {
      "hex": "#212638",
      "rgb": [
        33,
        38,
        56
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.11
      }
    },
    {
      "hex": "#303957",
      "rgb": [
        48,
        57,
        87
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.44
      }
    },
    {
      "hex": "#222639",
      "rgb": [
        34,
        38,
        57
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.12
      }
    },
    {
      "hex": "#2d3551",
      "rgb": [
        45,
        53,
        81
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.37
      }
    },
    {
      "hex": "#424d6c",
      "rgb": [
        66,
        77,
        108
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.48
      }
    },
    {
      "hex": "#303956",
      "rgb": [
        48,
        57,
        86
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.43
      }
    },
    {
      "hex": "#2f364d",
      "rgb": [
        47,
        54,
        77
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.24
      }
    },
    {
      "hex": "#3e4b74",
      "rgb": [
        62,
        75,
        116
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.74
      }
    },
    {
      "hex": "#394468",
      "rgb": [
        57,
        68,
        104
      ],
      "mix": {
        "a": "steel",
        "b": "darkest",
        "t": 0.38
      }
    },
    {
      "hex": "#485577",
      "rgb": [
        72,
        85,
        119
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.56
      }
    },
    {
      "hex": "#22273b",
      "rgb": [
        34,
        39,
        59
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.14
      }
    },
    {
      "hex": "#57699a",
      "rgb": [
        87,
        105,
        154
      ],
      "mix": {
        "a": "steelLight",
        "b": "steel",
        "t": 0.62
      }
    },
    {
      "hex": "#6988b0",
      "rgb": [
        105,
        136,
        176
      ],
      "mix": {
        "a": "steel",
        "b": "cyan",
        "t": 0.36
      }
    },
    {
      "hex": "#475c6e",
      "rgb": [
        71,
        92,
        110
      ],
      "mix": {
        "a": "darkest",
        "b": "cyan",
        "t": 0.33
      }
    },
    {
      "hex": "#43527e",
      "rgb": [
        67,
        82,
        126
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.85
      }
    },
    {
      "hex": "#4d5e8f",
      "rgb": [
        77,
        94,
        143
      ],
      "mix": {
        "a": "steel",
        "b": "steelLight",
        "t": 0.08
      }
    },
    {
      "hex": "#3c4663",
      "rgb": [
        60,
        70,
        99
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.41
      }
    },
    {
      "hex": "#23283c",
      "rgb": [
        35,
        40,
        60
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.15
      }
    },
    {
      "hex": "#323b5a",
      "rgb": [
        50,
        59,
        90
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.47
      }
    },
    {
      "hex": "#23293d",
      "rgb": [
        35,
        41,
        61
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.16
      }
    },
    {
      "hex": "#2f3855",
      "rgb": [
        47,
        56,
        85
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.41
      }
    },
    {
      "hex": "#444f6f",
      "rgb": [
        68,
        79,
        111
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.5
      }
    },
    {
      "hex": "#323c5b",
      "rgb": [
        50,
        60,
        91
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.48
      }
    },
    {
      "hex": "#313951",
      "rgb": [
        49,
        57,
        81
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.27
      }
    },
    {
      "hex": "#404e78",
      "rgb": [
        64,
        78,
        120
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.79
      }
    },
    {
      "hex": "#54638a",
      "rgb": [
        84,
        99,
        138
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.71
      }
    },
    {
      "hex": "#5e709b",
      "rgb": [
        94,
        112,
        155
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.84
      }
    },
    {
      "hex": "#43517d",
      "rgb": [
        67,
        81,
        125
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.84
      }
    },
    {
      "hex": "#4f5d82",
      "rgb": [
        79,
        93,
        130
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.65
      }
    },
    {
      "hex": "#333d5d",
      "rgb": [
        51,
        61,
        93
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.5
      }
    },
    {
      "hex": "#333e5e",
      "rgb": [
        51,
        62,
        94
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.51
      }
    },
    {
      "hex": "#3f4d75",
      "rgb": [
        63,
        77,
        117
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.76
      }
    },
    {
      "hex": "#55648c",
      "rgb": [
        85,
        100,
        140
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.72
      }
    },
    {
      "hex": "#3e4b73",
      "rgb": [
        62,
        75,
        115
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.73
      }
    },
    {
      "hex": "#505e84",
      "rgb": [
        80,
        94,
        132
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.66
      }
    },
    {
      "hex": "#3f4d76",
      "rgb": [
        63,
        77,
        118
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.77
      }
    },
    {
      "hex": "#495989",
      "rgb": [
        73,
        89,
        137
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.97
      }
    },
    {
      "hex": "#354062",
      "rgb": [
        53,
        64,
        98
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.55
      }
    },
    {
      "hex": "#4d3d39",
      "rgb": [
        77,
        61,
        57
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.23
      }
    },
    {
      "hex": "#26222f",
      "rgb": [
        38,
        34,
        47
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.05
      }
    },
    {
      "hex": "#3e3435",
      "rgb": [
        62,
        52,
        53
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.16
      }
    },
    {
      "hex": "#3c3335",
      "rgb": [
        60,
        51,
        53
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.15
      }
    },
    {
      "hex": "#5c463c",
      "rgb": [
        92,
        70,
        60
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.3
      }
    },
    {
      "hex": "#462e32",
      "rgb": [
        70,
        46,
        50
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.21
      }
    },
    {
      "hex": "#3c4970",
      "rgb": [
        60,
        73,
        112
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.7
      }
    },
    {
      "hex": "#3b476d",
      "rgb": [
        59,
        71,
        109
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.67
      }
    },
    {
      "hex": "#44537f",
      "rgb": [
        68,
        83,
        127
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.86
      }
    },
    {
      "hex": "#313b59",
      "rgb": [
        49,
        59,
        89
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.46
      }
    },
    {
      "hex": "#323a52",
      "rgb": [
        50,
        58,
        82
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.28
      }
    },
    {
      "hex": "#293049",
      "rgb": [
        41,
        48,
        73
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.29
      }
    },
    {
      "hex": "#272d44",
      "rgb": [
        39,
        45,
        68
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.23
      }
    },
    {
      "hex": "#3b4461",
      "rgb": [
        59,
        68,
        97
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.39
      }
    },
    {
      "hex": "#272c40",
      "rgb": [
        39,
        44,
        64
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.14
      }
    },
    {
      "hex": "#384366",
      "rgb": [
        56,
        67,
        102
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.6
      }
    },
    {
      "hex": "#6375a3",
      "rgb": [
        99,
        117,
        163
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.9
      }
    },
    {
      "hex": "#6a7eaf",
      "rgb": [
        106,
        126,
        175
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.99
      }
    },
    {
      "hex": "#546596",
      "rgb": [
        84,
        101,
        150
      ],
      "mix": {
        "a": "steel",
        "b": "steelLight",
        "t": 0.29
      }
    },
    {
      "hex": "#5d6e99",
      "rgb": [
        93,
        110,
        153
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.82
      }
    },
    {
      "hex": "#455172",
      "rgb": [
        69,
        81,
        114
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.52
      }
    },
    {
      "hex": "#465273",
      "rgb": [
        70,
        82,
        115
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.53
      }
    },
    {
      "hex": "#536188",
      "rgb": [
        83,
        97,
        136
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.69
      }
    },
    {
      "hex": "#6679a8",
      "rgb": [
        102,
        121,
        168
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.94
      }
    },
    {
      "hex": "#56668e",
      "rgb": [
        86,
        102,
        142
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.74
      }
    },
    {
      "hex": "#526086",
      "rgb": [
        82,
        96,
        134
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.68
      }
    },
    {
      "hex": "#5f719c",
      "rgb": [
        95,
        113,
        156
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.85
      }
    },
    {
      "hex": "#3d4a72",
      "rgb": [
        61,
        74,
        114
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.72
      }
    },
    {
      "hex": "#465684",
      "rgb": [
        70,
        86,
        132
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.91
      }
    },
    {
      "hex": "#493b38",
      "rgb": [
        73,
        59,
        56
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.21
      }
    },
    {
      "hex": "#20202e",
      "rgb": [
        32,
        32,
        46
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.02
      }
    },
    {
      "hex": "#3a3134",
      "rgb": [
        58,
        49,
        52
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.14
      }
    },
    {
      "hex": "#383034",
      "rgb": [
        56,
        48,
        52
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.13
      }
    },
    {
      "hex": "#56423a",
      "rgb": [
        86,
        66,
        58
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.27
      }
    },
    {
      "hex": "#402c31",
      "rgb": [
        64,
        44,
        49
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.18
      }
    },
    {
      "hex": "#3a466b",
      "rgb": [
        58,
        70,
        107
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.65
      }
    },
    {
      "hex": "#6f5240",
      "rgb": [
        111,
        82,
        64
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.39
      }
    },
    {
      "hex": "#674d3e",
      "rgb": [
        103,
        77,
        62
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.35
      }
    },
    {
      "hex": "#4b3c38",
      "rgb": [
        75,
        60,
        56
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.22
      }
    },
    {
      "hex": "#60493d",
      "rgb": [
        96,
        73,
        61
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.32
      }
    },
    {
      "hex": "#855f45",
      "rgb": [
        133,
        95,
        69
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.49
      }
    },
    {
      "hex": "#634a3d",
      "rgb": [
        99,
        74,
        61
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.33
      }
    },
    {
      "hex": "#515f85",
      "rgb": [
        81,
        95,
        133
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.67
      }
    },
    {
      "hex": "#455583",
      "rgb": [
        69,
        85,
        131
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.9
      }
    },
    {
      "hex": "#343c55",
      "rgb": [
        52,
        60,
        85
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.3
      }
    },
    {
      "hex": "#2b324c",
      "rgb": [
        43,
        50,
        76
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.32
      }
    },
    {
      "hex": "#1c202f",
      "rgb": [
        28,
        32,
        47
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.01
      }
    },
    {
      "hex": "#282f46",
      "rgb": [
        40,
        47,
        70
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.26
      }
    },
    {
      "hex": "#292e43",
      "rgb": [
        41,
        46,
        67
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.16
      }
    },
    {
      "hex": "#394569",
      "rgb": [
        57,
        69,
        105
      ],
      "mix": {
        "a": "darkest",
        "b": "steel",
        "t": 0.63
      }
    },
    {
      "hex": "#382930",
      "rgb": [
        56,
        41,
        48
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.14
      }
    },
    {
      "hex": "#5d3634",
      "rgb": [
        93,
        54,
        52
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.33
      }
    },
    {
      "hex": "#362830",
      "rgb": [
        54,
        40,
        48
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.13
      }
    },
    {
      "hex": "#513233",
      "rgb": [
        81,
        50,
        51
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.27
      }
    },
    {
      "hex": "#4f3e39",
      "rgb": [
        79,
        62,
        57
      ],
      "mix": {
        "a": "darkest",
        "b": "orangeLight",
        "t": 0.24
      }
    },
    {
      "hex": "#445070",
      "rgb": [
        68,
        80,
        112
      ],
      "mix": {
        "a": "darkest",
        "b": "steelLight",
        "t": 0.51
      }
    },
    {
      "hex": "#442d31",
      "rgb": [
        68,
        45,
        49
      ],
      "mix": {
        "a": "darkest",
        "b": "orange",
        "t": 0.2
      }
    },
    {
      "hex": "#7693be",
      "rgb": [
        118,
        147,
        190
      ],
      "mix": {
        "a": "steelLight",
        "b": "cyan",
        "t": 0.22
      }
    },
    {
      "hex": "#5c6fa0",
      "rgb": [
        92,
        111,
        160
      ],
      "mix": {
        "a": "steel",
        "b": "steelLight",
        "t": 0.55
      }
    },
    {
      "hex": "#7895c0",
      "rgb": [
        120,
        149,
        192
      ],
      "mix": {
        "a": "steelLight",
        "b": "cyan",
        "t": 0.25
      }
    }
  ]
}
```

## 7. Полный текст `.colors.txt` (42 файлов)

### 01-ash_outpost-a.colors.txt

```
#293048:59272 #212638:4028 #303957:1916 #2d3551:256 #222639:64
```

### 01-ash_outpost-b.colors.txt

```
#293048:59904 #212638:3256 #303957:1912 #2d3551:288 #222639:176
```

### 01-ash_outpost-c.colors.txt

```
#293048:60180 #212638:3016 #303957:1980 #2d3551:264 #222639:96
```

### 01-ash_outpost.colors.txt

```
#293048:119529 #1c1f2e:54386 #212638:8541 #394468:8363 #2d3551:7848 #22273b:7506 #303957:5829 #222639:4866 #3e4b74:3704 #42507b:1610 #485577:1556 #39456a:1406 #57699a:1326 #6988b0:1122 #3a435f:1072 #4b5c8d:756 #424d6c:738 #303956:229 #475c6e:13
```

### 02-ash_depot-a.colors.txt

```
#2b324c:45232 #23283c:9668 #323b5a:8416 #23293d:1980 #2f3855:240
```

### 02-ash_depot-b.colors.txt

```
#2b324c:45352 #23283c:9628 #323b5a:8416 #23293d:1900 #2f3855:240
```

### 02-ash_depot-c.colors.txt

```
#2b324c:45176 #23283c:9688 #323b5a:8436 #23293d:1996 #2f3855:240
```

### 02-ash_depot.colors.txt

```
#2b324c:87588 #1c1f2e:56555 #23283c:18994 #323b5a:18031 #43527e:10007 #394468:8363 #22273b:7506 #23293d:7246 #2f3855:3343 #404e78:2529 #39456a:2163 #4d5e8f:1630 #485577:1556 #57699a:1372 #3c4663:1322 #323c5b:725 #6988b0:601 #444f6f:426 #475c6e:394 #222639:49
```

### 03-ash_reactor-a.colors.txt

```
#3a476c:56136 #333d5d:4024 #42507b:2776 #333e5e:2512 #3f4d75:88
```

### 03-ash_reactor-b.colors.txt

```
#3a476c:50572 #333d5d:6008 #42507b:4888 #333e5e:3980 #3f4d75:88
```

### 03-ash_reactor-c.colors.txt

```
#3a476c:58748 #333d5d:3028 #42507b:2416 #333e5e:1256 #3f4d75:88
```

### 03-ash_reactor.colors.txt

```
#3a476c:106942 #1c1f2e:57145 #54638a:8911 #333e5e:8444 #394468:8356 #333d5d:7737 #22273b:7498 #42507b:6258 #505e84:6129 #3f4d75:3175 #43517d:2910 #485577:1841 #5e709b:1813 #57699a:1523 #6988b0:1174 #4f5d82:299 #55648c:180 #222639:43 #475c6e:13 #3e4b73:6 #9fd8f0:3
```

### 04-ash_yard-a.colors.txt

```
#382930:64524 #3c3335:792 #26222f:220
```

### 04-ash_yard-b.colors.txt

```
#382930:64144 #3c3335:784 #26222f:608
```

### 04-ash_yard-c.colors.txt

```
#382930:61664 #3e3435:1904 #26222f:1216 #3c3335:752
```

### 04-ash_yard.colors.txt

```
#382930:120627 #1c1f2e:56931 #3c4970:11294 #394468:8362 #22273b:7494 #3f4d76:7331 #3c3335:4166 #26222f:3758 #354062:2830 #485577:1556 #495989:1545 #57699a:1357 #3e3435:1175 #6988b0:604 #475c6e:555 #462e32:392 #4d3d39:248 #5c463c:114 #222639:61
```

### 05-ash_lair-a.colors.txt

```
#22273a:64524 #272d44:792 #1c1f2e:220
```

### 05-ash_lair-b.colors.txt

```
#22273a:64132 #272d44:792 #1c1f2e:612
```

### 05-ash_lair-c.colors.txt

```
#22273a:61004 #293049:2324 #1c1f2e:1444 #272d44:764
```

### 05-ash_lair.colors.txt

```
#22273a:131963 #1c1f2e:58787 #394468:8363 #22273b:7506 #384366:6313 #272d44:4546 #3b476d:4402 #485577:1556 #313b59:1423 #57699a:1405 #6988b0:1190 #293049:986 #323a52:949 #44537f:788 #3b4461:100 #222639:43 #e2653f:39 #f2a25c:28 #475c6e:13
```

### 06-lab-a.colors.txt

```
#4d5b7f:59260 #455172:4020 #55648c:1912 #465273:256 #536188:88
```

### 06-lab-b.colors.txt

```
#4d5b7f:55084 #455172:6012 #55648c:3840 #465273:512 #536188:88
```

### 06-lab-c.colors.txt

```
#4d5b7f:60300 #455172:3036 #55648c:1984 #465273:128 #536188:88
```

### 06-lab.colors.txt

```
#4d5b7f:111154 #1c1f2e:57478 #6375a3:11811 #394468:8362 #455172:7626 #22273b:7480 #5f719c:5611 #55648c:4512 #465273:3761 #536188:3280 #546596:2990 #6a7eaf:1980 #485577:1556 #57699a:1408 #6988b0:927 #56668e:217 #5d6e99:77 #6679a8:74 #222639:52 #9fd8f0:31 #475c6e:13
```

### 07-dock-a.colors.txt

```
#342730:45304 #20202e:11592 #3a3134:8404 #383034:236
```

### 07-dock-b.colors.txt

```
#342730:52232 #20202e:8848 #3a3134:4216 #383034:240
```

### 07-dock-c.colors.txt

```
#342730:45212 #20202e:11668 #3a3134:8416 #383034:240
```

### 07-dock.colors.txt

```
#342730:84079 #1c1f2e:57091 #20202e:26078 #3a3134:17256 #3d4a72:13104 #394468:8363 #22273b:7491 #333e5e:3897 #383034:3582 #3a466b:3384 #465684:2117 #485577:1556 #57699a:1300 #6988b0:865 #402c31:72 #56423a:65 #222639:49 #493b38:38 #475c6e:13
```

### 08-wasteland-a.colors.txt

```
#58443b:64532 #4b3c38:504 #674d3e:260 #60493d:240
```

### 08-wasteland-b.colors.txt

```
#58443b:64484 #4b3c38:568 #674d3e:248 #60493d:236
```

### 08-wasteland-c.colors.txt

```
#58443b:40544 #60493d:24488 #4b3c38:324 #674d3e:180
```

### 08-wasteland.colors.txt

```
#58443b:122861 #1c1f2e:56265 #55648c:12646 #394468:8363 #22273b:7506 #4b3c38:5509 #60493d:3285 #44537f:2797 #515f85:2614 #5f719c:2200 #674d3e:1780 #485577:1556 #57699a:1251 #6988b0:605 #475c6e:587 #634a3d:300 #6f5240:198 #222639:41 #855f45:36
```

### 09-crypt-a.colors.txt

```
#23293d:59188 #1c1f2e:4020 #2b324c:1908 #282f46:276 #1c202f:144
```

### 09-crypt-b.colors.txt

```
#23293d:59844 #1c1f2e:3244 #2b324c:1920 #282f46:304 #1c202f:224
```

### 09-crypt-c.colors.txt

```
#23293d:60244 #1c1f2e:3032 #2b324c:1980 #282f46:248 #1c202f:32
```

### 09-crypt.colors.txt

```
#23293d:109498 #1c1f2e:65492 #39456a:11262 #394468:8362 #22273b:7479 #3c4970:7366 #2b324c:4734 #282f46:3198 #1c202f:2986 #333d5d:2819 #485577:1556 #455583:1554 #57699a:1378 #343c55:1287 #6988b0:605 #475c6e:502 #3c4663:280 #222639:42
```

### 10-throne-a.colors.txt

```
#4a2f32:55544 #382930:4020 #362830:3800 #5d3634:1908 #513233:264
```

### 10-throne-b.colors.txt

```
#4a2f32:59916 #382930:3260 #5d3634:1912 #513233:288 #362830:160
```

### 10-throne-c.colors.txt

```
#4a2f32:60220 #382930:3020 #5d3634:1976 #513233:256 #362830:64
```

### 10-throne.colors.txt

```
#4a2f32:100720 #1c1f2e:57632 #485577:15853 #362830:11231 #394468:8363 #382930:7517 #22273b:7506 #513233:5828 #5d3634:4407 #445070:2816 #394569:2794 #536188:2367 #57699a:1335 #6988b0:1191 #402c31:397 #442d31:178 #674d3e:108 #4f3e39:88 #222639:56 #475c6e:13
```

### all-objects.colors.txt

```
#212638:1221959 #1c1f2e:264222 #6b7fb0:66329 #5c6fa0:14475 #7693be:12031 #3c4663:4165 #4b3c38:3775 #222639:3760 #343c55:3325 #323a52:2130 #323c5b:2115 #303957:2010 #20202e:1970 #56668e:1875 #26222f:1860 #42507b:1710 #3a435f:1640 #5d6e99:1625 #462e32:1610 #333e5e:1480 #424d6c:1410 #56423a:1330 #444f6f:1290 #4d3d39:1120 #402c31:1090 #634a3d:1090 #6679a8:1080 #3e3435:990 #485577:950 #2b324c:885 #6f5240:880 #4f5d82:835 #55648c:730 #3f4d75:710 #493b38:520 #3a3134:450 #293049:380 #9fd8f0:360 #303956:340 #23293d:330 #5c463c:290 #3b4461:260 #674d3e:230 #383034:200 #e2653f:189 #855f45:180 #60493d:170 #f2a25c:135 #323b5a:110 #536188:100 #2d3551:50 #3e4b73:30 #1c202f:20
```

### silhouettes.colors.txt

```
#212638:1022633 #1c1f2e:383666 #6b7fb0:109991 #7895c0:10505 #5c6fa0:2005
```

## 8. Перенос (решение автора)

- Все 114 файлов перенесены `git mv` из `scene_ai2/` в `scene_ai1/` (коммит `dde5b23`, отдельно от отчёта). Python-пакет `scene_ai2/*.py` не тронут; `import scene_ai2` работает.
- PNG по путям манифеста: `scenes/` (10), `tiles/` (30), `objects/` (2). Остальные файлы — в корне `scene_ai1/`.
- SHA-256 и размеры всех 114 файлов на новых местах совпадают с `inventory_ai1.txt` (проверено по basename). Скрипты: `relocate_ai1.py dry|move`.
- Инвентарь `inventory_ai1.txt` сохраняет старые пути `scene_ai2/…` как исторические.

## 9. Файлы, на которые манифест НЕ ссылается

Манифест ссылается на 42 PNG (`assets`). Остальные 72 файла: 42 `.colors.txt` (по одному на каждый PNG; манифест их не перечисляет, README называет их контрольными списками) и 30 прочих. Дублей PNG по SHA-256 нет.

| Файл | Предполагаемая роль |
|---|---|
| manifest.json | манифест ассетов (сам не ссылается на себя) |
| color-audit.json | аудит цветов: вне палитры, чёрный, gold по сценам |
| README.md | описание пакета фазы 1 |
| Пепельная_арена_документ_фазы_1.md | документ фазы 1: формулы, правила, однострочные счётчики |
| package.json, package-lock.json, tsconfig.json, vite.config.ts | сборка TS/Vite-проекта |
| index.html, index.css, refinements.css, favicon.svg | оболочка страницы и стили |
| main.tsx, App.tsx, ui.tsx, PixelCanvas.tsx, SceneWorkspace.tsx, ProjectPages.tsx | интерфейс редактора сцен |
| engine.ts, project.ts, document.ts, export.ts, assets.ts, cn.ts | движок, проект, документ, экспорт; cn — утилита классов |
| generate-assets.ts | скрипт генерации PNG (вероятный источник ассетов) |
| test-browser.mjs | браузерный тест |
| ibm-plex-mono.ttf, manrope-bold.ttf, manrope-regular.ttf, manrope-semibold.ttf | шрифты интерфейса редактора, не ассеты сцен |

Варианты `-a/-b/-c` — не дубли: это три тайла на тему, все три перечислены в манифесте (`tiles/`).

Расхождение манифеста и файлов цветов: в `manifest.colors` 109 hex, в `.colors.txt` тоже 109, но 7 не совпадают в обе стороны. Список: `manifest_vs_files_ai1.txt`.

В поле `mix` манифеста используются имена палитры ИИ2 (`darkest`, `steel`, `steelLight`, `orange`, `orangeLight`, `cyan`, `gold`), а не коды ui2 (P00–P11, M01–M14). Из 109 hex в ядре ui2 только 3 (#1c1f2e, #e2653f, #9fd8f0 — P01, P08, P09).

## 10. Hex по сценам и темам

```
# тем/объектов: 12; уникальных hex: 109; из них в ядре ui2: 3

## ash_depot: уник. hex 20; ядро 1; вне ядра 19
  ядро: #1c1f2e P01 (56555)
  вне ядра: #2b324c (223348), #23283c (47978), #323b5a (43299), #23293d (13122), #43527e (10007), #394468 (8363), #22273b (7506), #2f3855 (4063), #404e78 (2529), #39456a (2163), #4d5e8f (1630), #485577 (1556), #57699a (1372), #3c4663 (1322), #323c5b (725), #6988b0 (601), #444f6f (426), #475c6e (394), #222639 (49)

## ash_lair: уник. hex 19; ядро 2; вне ядра 17
  ядро: #1c1f2e P01 (61063), #e2653f P08 (39)
  вне ядра: #22273a (321623), #394468 (8363), #22273b (7506), #272d44 (6894), #384366 (6313), #3b476d (4402), #293049 (3310), #485577 (1556), #313b59 (1423), #57699a (1405), #6988b0 (1190), #323a52 (949), #44537f (788), #3b4461 (100), #222639 (43), #f2a25c (28), #475c6e (13)

## ash_outpost: уник. hex 19; ядро 1; вне ядра 18
  ядро: #1c1f2e P01 (54386)
  вне ядра: #293048 (298885), #212638 (18841), #303957 (11637), #2d3551 (8656), #394468 (8363), #22273b (7506), #222639 (5202), #3e4b74 (3704), #42507b (1610), #485577 (1556), #39456a (1406), #57699a (1326), #6988b0 (1122), #3a435f (1072), #4b5c8d (756), #424d6c (738), #303956 (229), #475c6e (13)

## ash_reactor: уник. hex 21; ядро 2; вне ядра 19
  ядро: #1c1f2e P01 (57145), #9fd8f0 P09 (3)
  вне ядра: #3a476c (272398), #333d5d (20797), #42507b (16338), #333e5e (16192), #54638a (8911), #394468 (8356), #22273b (7498), #505e84 (6129), #3f4d75 (3439), #43517d (2910), #485577 (1841), #5e709b (1813), #57699a (1523), #6988b0 (1174), #4f5d82 (299), #55648c (180), #222639 (43), #475c6e (13), #3e4b73 (6)

## ash_yard: уник. hex 19; ядро 1; вне ядра 18
  ядро: #1c1f2e P01 (56931)
  вне ядра: #382930 (310959), #3c4970 (11294), #394468 (8362), #22273b (7494), #3f4d76 (7331), #3c3335 (6494), #26222f (5802), #3e3435 (3079), #354062 (2830), #485577 (1556), #495989 (1545), #57699a (1357), #6988b0 (604), #475c6e (555), #462e32 (392), #4d3d39 (248), #5c463c (114), #222639 (61)

## crypt: уник. hex 18; ядро 1; вне ядра 17
  ядро: #1c1f2e P01 (75788)
  вне ядра: #23293d (288774), #39456a (11262), #2b324c (10542), #394468 (8362), #22273b (7479), #3c4970 (7366), #282f46 (4026), #1c202f (3386), #333d5d (2819), #485577 (1556), #455583 (1554), #57699a (1378), #343c55 (1287), #6988b0 (605), #475c6e (502), #3c4663 (280), #222639 (42)

## dock: уник. hex 19; ядро 1; вне ядра 18
  ядро: #1c1f2e P01 (57091)
  вне ядра: #342730 (226827), #20202e (58186), #3a3134 (38292), #3d4a72 (13104), #394468 (8363), #22273b (7491), #383034 (4298), #333e5e (3897), #3a466b (3384), #465684 (2117), #485577 (1556), #57699a (1300), #6988b0 (865), #402c31 (72), #56423a (65), #222639 (49), #493b38 (38), #475c6e (13)

## lab: уник. hex 21; ядро 2; вне ядра 19
  ядро: #1c1f2e P01 (57478), #9fd8f0 P09 (31)
  вне ядра: #4d5b7f (285798), #455172 (20694), #55648c (12248), #6375a3 (11811), #394468 (8362), #22273b (7480), #5f719c (5611), #465273 (4657), #536188 (3544), #546596 (2990), #6a7eaf (1980), #485577 (1556), #57699a (1408), #6988b0 (927), #56668e (217), #5d6e99 (77), #6679a8 (74), #222639 (52), #475c6e (13)

## throne: уник. hex 20; ядро 1; вне ядра 19
  ядро: #1c1f2e P01 (57632)
  вне ядра: #4a2f32 (276400), #382930 (17817), #485577 (15853), #362830 (15255), #5d3634 (10203), #394468 (8363), #22273b (7506), #513233 (6636), #445070 (2816), #394569 (2794), #536188 (2367), #57699a (1335), #6988b0 (1191), #402c31 (397), #442d31 (178), #674d3e (108), #4f3e39 (88), #222639 (56), #475c6e (13)

## wasteland: уник. hex 19; ядро 1; вне ядра 18
  ядро: #1c1f2e P01 (56265)
  вне ядра: #58443b (292421), #60493d (28249), #55648c (12646), #394468 (8363), #22273b (7506), #4b3c38 (6905), #44537f (2797), #515f85 (2614), #674d3e (2468), #5f719c (2200), #485577 (1556), #57699a (1251), #6988b0 (605), #475c6e (587), #634a3d (300), #6f5240 (198), #222639 (41), #855f45 (36)

## all-objects: уник. hex 53; ядро 3; вне ядра 50
  ядро: #1c1f2e P01 (264222), #9fd8f0 P09 (360), #e2653f P08 (189)
  вне ядра: #212638 (1221959), #6b7fb0 (66329), #5c6fa0 (14475), #7693be (12031), #3c4663 (4165), #4b3c38 (3775), #222639 (3760), #343c55 (3325), #323a52 (2130), #323c5b (2115), #303957 (2010), #20202e (1970), #56668e (1875), #26222f (1860), #42507b (1710), #3a435f (1640), #5d6e99 (1625), #462e32 (1610), #333e5e (1480), #424d6c (1410), #56423a (1330), #444f6f (1290), #4d3d39 (1120), #402c31 (1090), #634a3d (1090), #6679a8 (1080), #3e3435 (990), #485577 (950), #2b324c (885), #6f5240 (880), #4f5d82 (835), #55648c (730), #3f4d75 (710), #493b38 (520), #3a3134 (450), #293049 (380), #303956 (340), #23293d (330), #5c463c (290), #3b4461 (260), #674d3e (230), #383034 (200), #855f45 (180), #60493d (170), #f2a25c (135), #323b5a (110), #536188 (100), #2d3551 (50), #3e4b73 (30), #1c202f (20)

## silhouettes: уник. hex 5; ядро 1; вне ядра 4
  ядро: #1c1f2e P01 (383666)
  вне ядра: #212638 (1022633), #6b7fb0 (109991), #7895c0 (10505), #5c6fa0 (2005)

## вне ядра, всего: 106 уникальных hex
```

## 11. Что не сделано

- Ассеты в игру не подключены, код отрисовки не менялся (по указанию).
- Расхождение манифеста и файлов цветов (7 hex) — решение автора.
- Алгоритм поля `checksum` неизвестен.
