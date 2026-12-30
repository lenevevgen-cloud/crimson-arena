import { useState } from 'react';
import { ArenaViewer, layoutJson } from '@/components/ArenaViewer';
import { ControlPanel } from '@/components/ControlPanel';
import { HeroGlyph } from '@/components/Hero';
import { SilhouetteGrid, SpriteGrid } from '@/components/SpriteCards';
import { Btn, DownloadIcon, Section, Segmented, Toggle } from '@/components/ui';
import { ASSETS, grave, silSrc, spriteSrc } from '@/lib/assets';
import { downloadBlob, imageToPngBlob, urlToBytes } from '@/lib/download';
import { makeZip, type ZipEntry } from '@/lib/zip';

const README = `GRAVE — биом «Кладбище» для top-down шутера
=============================================
arena_1024.png / .jpg  — арена целиком: пол + стены + ${grave.stats.objects} предмета (${grave.stats.groups} групп), мягкие тени запечены
floor_1024.png / .jpg  — фон: пол со стенами без предметов
sprites/               — ${grave.sprites.length} спрайтов (12 видов × 2 варианта), прозрачный фон, без тени, 60–120 px по длинной стороне
silhouettes/           — силуэты тех же спрайтов (чёрный цвет, альфа = форма)
arena_mask.png         — силуэты всех предметов в координатах арены (маска коллизий)
layout.json            — раскладка: x/y центра, left/top, w/h, поворот, отражение, группа

Тень в движке (в спрайтах её нет):
  высокие предметы — смещение (5, 8), blur 6, непрозрачность 62%
  плоские предметы — смещение (2, 3), blur 3, непрозрачность 50%
Герой: ${grave.heroSize} px. Свет — сверху-слева.
`;

const NAV = [
  { id: 'arena', label: 'Арена' },
  { id: 'floor', label: 'Фон' },
  { id: 'sprites', label: 'Спрайты' },
  { id: 'silhouettes', label: 'Силуэты' },
  { id: 'control', label: 'Контроль' },
];

export default function App() {
  const [zipBusy, setZipBusy] = useState(false);
  const [spriteScale, setSpriteScale] = useState<1 | 2>(1);
  const [silScale, setSilScale] = useState<1 | 2>(1);
  const [silInverted, setSilInverted] = useState(false);

  const downloadAll = async () => {
    setZipBusy(true);
    try {
      const files: ZipEntry[] = [];
      const enc = new TextEncoder();
      const add = async (name: string, src: string) => files.push({ name: `grave/${name}`, data: await urlToBytes(src) });
      files.push({ name: 'grave/arena_1024.png', data: new Uint8Array(await (await imageToPngBlob(ASSETS.arenaJpg)).arrayBuffer()) });
      await add('arena_1024.jpg', ASSETS.arenaJpg);
      files.push({ name: 'grave/floor_1024.png', data: new Uint8Array(await (await imageToPngBlob(ASSETS.floorJpg)).arrayBuffer()) });
      await add('floor_1024.jpg', ASSETS.floorJpg);
      await add('arena_mask.png', ASSETS.maskPng);
      for (const s of grave.sprites) {
        await add(`sprites/${s.id}.png`, spriteSrc(s.id));
        await add(`silhouettes/${s.id}_sil.png`, silSrc(s.id));
      }
      files.push({ name: 'grave/layout.json', data: enc.encode(JSON.stringify(layoutJson(), null, 2)) });
      files.push({ name: 'grave/README.txt', data: enc.encode(README) });
      downloadBlob(makeZip(files), 'grave_biome_kit.zip');
    } finally {
      setZipBusy(false);
    }
  };

  return (
    <div className="page-backdrop relative min-h-screen">
      <div className="grain pointer-events-none fixed inset-0 opacity-60" />

      <header className="sticky top-0 z-40 border-b border-ink-700/60 bg-ink-950/80 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-[1240px] items-center gap-4 px-4 sm:px-6">
          <a href="#top" className="flex items-center gap-2.5">
            <span className="grid h-9 w-9 place-items-center rounded-lg border border-ink-600 bg-ink-850">
              <svg viewBox="0 0 24 24" className="h-5 w-5 text-bone-200" fill="none" aria-hidden>
                <path d="M7 21V9.5a5 5 0 0 1 10 0V21" stroke="currentColor" strokeWidth="1.6" />
                <path d="M12 9v6M9.5 11.5h5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                <path d="M4 21h16" stroke="#9aa75a" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
            </span>
            <span className="leading-none">
              <span className="block font-display text-[15px] tracking-[0.18em] text-bone-50">GRAVE</span>
              <span className="block text-[10px] uppercase tracking-[0.22em] text-bone-500">biome kit</span>
            </span>
          </a>
          <nav className="ml-4 hidden items-center gap-1 md:flex">
            {NAV.map((n) => (
              <a key={n.id} href={`#${n.id}`} className="rounded-md px-3 py-1.5 text-sm text-bone-400 transition-colors hover:bg-ink-800 hover:text-bone-50">
                {n.label}
              </a>
            ))}
          </nav>
          <Btn variant="primary" className="ml-auto" disabled={zipBusy} onClick={downloadAll}>
            <DownloadIcon /> {zipBusy ? 'Собираю ZIP…' : 'Скачать всё (ZIP)'}
          </Btn>
        </div>
      </header>

      <main id="top" className="relative mx-auto max-w-[1240px] space-y-20 px-4 pb-24 pt-10 sm:px-6">
        {/* intro */}
        <div className="grid items-center gap-8 lg:grid-cols-[1.25fr_1fr]">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-moss-600/50 bg-moss-700/20 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em] text-moss-300">
              Биом · grave · top-down shooter
            </div>
            <h1 className="font-display text-4xl leading-[1.05] text-bone-50 sm:text-5xl lg:text-6xl">
              Кладбище:
              <br />
              <span className="text-bone-300">арена, фон, спрайты</span>
            </h1>
            <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-bone-400">
              Живописная фактура в духе референса: тёмная земля с оливковым мхом, обломки плит, трещины и пятна по всей
              площади, рельефная разрушенная стена по периметру. {grave.stats.objects} предмета в {grave.stats.groups} группах
              у стен и в средней зоне, свободный, но не пустой центр. Каждый предмет — отдельный спрайт 60–120 px без тени и
              его силуэт.
            </p>
            <div className="mt-7 flex flex-wrap gap-2 text-xs">
              {[
                `${grave.arena.w}×${grave.arena.h} px`,
                `${grave.types.length} видов × 2 варианта`,
                `герой ${grave.heroSize} px`,
                `оранжевый ${grave.stats.orangePct}%`,
                'свет сверху-слева',
              ].map((c) => (
                <span key={c} className="rounded-full border border-ink-600 bg-ink-900/70 px-3 py-1.5 text-bone-300">
                  {c}
                </span>
              ))}
            </div>
          </div>
          <a href="#arena" className="group relative block">
            <div className="frame-glow overflow-hidden rounded-2xl border border-ink-700">
              <img src={ASSETS.arenaJpg} alt="Превью арены" className="block aspect-square w-full object-cover transition-transform duration-700 group-hover:scale-[1.03]" />
            </div>
            <div className="absolute -bottom-4 -left-4 hidden items-center gap-3 rounded-xl border border-ink-600 bg-ink-900/95 px-3 py-2 shadow-2xl sm:flex">
              <span className="h-10 w-10">
                <HeroGlyph />
              </span>
              <span className="text-xs leading-tight text-bone-300">
                Масштаб героя
                <br />
                <span className="text-bone-500">68 px ≈ надгробие</span>
              </span>
            </div>
          </a>
        </div>

        <Section
          id="arena"
          index="01"
          kicker="арена целиком"
          title="Арена с предметами"
          subtitle={
            <>
              Пол и стена по периметру, на полу {grave.stats.objects} предмета из перечня, группами по 2–3: кластеры в углах, вдоль стен и в
              средней зоне. Центр (28% площади) занят предметами лишь на {grave.stats.centerCoveragePct}%, но покрыт той же фактурой. Тени мягкие,
              запечены только в арене.
            </>
          }
        >
          <ArenaViewer variant="arena" />
        </Section>

        <Section
          id="floor"
          index="02"
          kicker="фон"
          title="Пол со стенами, без предметов"
          subtitle="Заполненная фактура: охристая пыль и тёмная земля, частично утопленные плиты без сетки, трещины, мох, камешки; светлое пятно в центре и затемнение к углам. Стена — рельефная полоса из камня, мха и корней, светлее пола."
        >
          <ArenaViewer variant="floor" />
        </Section>

        <Section
          id="sprites"
          index="03"
          kicker="спрайты"
          title="Предметы — отдельные спрайты"
          subtitle="Прозрачный фон, без тени, длинная сторона 60–120 px. Показаны в масштабе 1:1 рядом с кольцом героя 68 px. Свет сверху-слева, как на арене."
          aside={
            <Segmented<1 | 2>
              value={spriteScale}
              onChange={setSpriteScale}
              options={[
                { value: 1, label: '1×' },
                { value: 2, label: '2×' },
              ]}
            />
          }
        >
          <SpriteGrid scale={spriteScale} />
        </Section>

        <Section
          id="silhouettes"
          index="04"
          kicker="силуэты"
          title="Силуэт каждого предмета"
          subtitle="Отдельные PNG того же размера, что и спрайты: чёрная заливка, альфа повторяет форму. Подходят для коллизий, хит-флэша и масок."
          aside={
            <>
              <Toggle on={silInverted} onChange={setSilInverted}>
                Инверсия
              </Toggle>
              <Segmented<1 | 2>
                value={silScale}
                onChange={setSilScale}
                options={[
                  { value: 1, label: '1×' },
                  { value: 2, label: '2×' },
                ]}
              />
            </>
          }
        >
          <SilhouetteGrid scale={silScale} inverted={silInverted} />
        </Section>

        <Section
          id="control"
          index="05"
          kicker="контроль"
          title="Палитра, метрики, раскладка"
          subtitle="Проверка требований: размеры предметов, плотность, доля оранжевого, яркость, свободный центр."
        >
          <ControlPanel />
        </Section>
      </main>

      <footer className="relative border-t border-ink-700/60">
        <div className="mx-auto flex max-w-[1240px] flex-wrap items-center justify-between gap-3 px-4 py-6 text-xs text-bone-500 sm:px-6">
          <span>GRAVE biome kit · арена 1024×1024 · {grave.sprites.length} спрайтов + {grave.sprites.length} силуэтов</span>
          <span>Все ассеты встроены в страницу и скачиваются по отдельности или одним архивом.</span>
        </div>
      </footer>
    </div>
  );
}
