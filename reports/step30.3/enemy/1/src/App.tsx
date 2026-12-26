import { useMemo, useState } from 'react';
import EnemyCard from './components/EnemyCard';
import { ENEMIES } from './game/enemies';
import { PALETTE } from './engine/pixel';

type Filter = 'all' | 'enemy' | 'boss';

const STYLE_RULES = [
  'Один главный свет сверху-слева; 3 ступени светотени на каждом объёме.',
  'Затенение по нижней кромке форм (AO) и тонкий rim-light на освещённой стороне.',
  'Контур — тёмный черно-синий ink. Белых контуров, глоу и неона нет.',
  'Мягкая контактная тень под существом (дизеринг по краю).',
  'Пиксельная сетка чистая, без сглаживания. Силуэт читается в толпе и на 40 px.',
];

const FILTERS: { key: Filter; label: string }[] = [
  { key: 'all', label: 'Все' },
  { key: 'enemy', label: 'Враги' },
  { key: 'boss', label: 'Боссы' },
];

export default function App() {
  const [filter, setFilter] = useState<Filter>('all');

  const list = useMemo(
    () => ENEMIES.filter((e) => filter === 'all' || e.kind === filter),
    [filter],
  );

  const enemyCount = ENEMIES.filter((e) => e.kind === 'enemy').length;
  const bossCount = ENEMIES.filter((e) => e.kind === 'boss').length;

  return (
    <div className="min-h-screen bg-[#0c0b10] text-stone-200">
      <div className="mx-auto max-w-7xl px-5 py-10">
        <header className="space-y-4">
          <p className="text-xs font-medium uppercase tracking-[0.25em] text-[#b08d6a]">Кодекс · тёмный экшн-роглайк</p>
          <h1 className="text-4xl font-semibold tracking-tight text-[#e6dccb]">Пиксель-арт врагов и боссов</h1>
          <p className="max-w-3xl text-stone-400">
            Топ-даун (3/4) спрайты в стиле пререндеренных врагов конца 90-х. Каждый враг — лист кадров (покой, ходьба,
            атака и особые состояния), отдельная иконка для кодекса и подписи кадров. Листы и иконки можно скачать в PNG.
          </p>
        </header>

        <section className="mt-8 grid gap-4 rounded-2xl border border-[#2b2733] bg-[#15131b] p-5 lg:grid-cols-[1fr_auto]">
          <div>
            <h2 className="mb-3 text-xs font-medium uppercase tracking-widest text-[#b08d6a]">Общий стиль партии</h2>
            <ul className="space-y-1.5 text-sm text-stone-300">
              {STYLE_RULES.map((r) => (
                <li key={r} className="flex gap-2">
                  <span className="text-[#b08d6a]">—</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className="mb-3 text-xs font-medium uppercase tracking-widest text-[#b08d6a]">Палитра (тень → свет)</h2>
            <div className="space-y-1.5">
              {Object.entries(PALETTE).map(([name, ramp]) => (
                <div key={name} className="flex items-center gap-3">
                  <span className="w-16 text-[11px] text-stone-500">{name}</span>
                  <div className="flex overflow-hidden rounded border border-[#2b2733]">
                    {ramp.map((c, i) => (
                      <span key={i} className="h-4 w-6" style={{ background: c }} />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <nav className="mt-8 flex flex-wrap items-center gap-2">
          {FILTERS.map((f) => {
            const count = f.key === 'all' ? ENEMIES.length : f.key === 'enemy' ? enemyCount : bossCount;
            const active = filter === f.key;
            return (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={`rounded-full border px-4 py-1.5 text-sm transition ${
                  active
                    ? 'border-[#b08d6a] bg-[#2a2129] text-[#e6dccb]'
                    : 'border-[#2b2733] bg-[#15131b] text-stone-400 hover:text-stone-200'
                }`}
              >
                {f.label} <span className="text-stone-600">{count}</span>
              </button>
            );
          })}
        </nav>

        <div className="mt-6 grid gap-6 xl:grid-cols-2">
          {list.map((e) => (
            <EnemyCard key={e.id} enemy={e} />
          ))}
        </div>

        <footer className="mt-12 border-t border-[#2b2733] pt-6 text-xs text-stone-600">
          Спрайты процедурно построены на canvas: свет, ступени теней, AO, rim-light и контуры считаются на каждом пикселе.
        </footer>
      </div>
    </div>
  );
}
