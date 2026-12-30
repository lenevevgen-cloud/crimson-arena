import { grave, spriteSrc, typeInfo } from '@/lib/assets';
import { cn } from '@/utils/cn';
import { Stat } from './ui';

export function ControlPanel() {
  const s = grave.stats;
  const lengths = grave.sprites.map((sp) => Math.max(sp.w, sp.h) - 2); // minus 1px transparent padding each side
  const minLen = Math.min(...lengths);
  const maxLen = Math.max(...lengths);
  const counts = grave.types.map((t) => ({ t, n: grave.layout.filter((l) => l.type === t.id).length }));
  const groupSizes = [...new Set(grave.layout.map((l) => l.group))].map((g) => grave.layout.filter((l) => l.group === g).length);

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        <Stat label="Предметов" value={s.objects} hint={`в ${s.groups} группах по ${Math.min(...groupSizes)}–${Math.max(...groupSizes)}`} tone="ok" />
        <Stat label="Видов" value={`${grave.types.length} × 2`} hint="каждый вид в двух вариантах" tone="ok" />
        <Stat label="Длина предмета" value={`${minLen}–${maxLen} px`} hint={`герой — ${grave.heroSize} px`} tone="ok" />
        <Stat label="Оранжевый" value={`${s.orangePct}%`} hint="лимит ≤ 3%, только блики фонарей" tone="ok" />
        <Stat label={`Центр ${s.centerZonePct}%`} value={`${s.centerCoveragePct}%`} hint={`занято предметами; по краям — ${s.outerCoveragePct}%`} tone="ok" />
        <Stat
          label="Стена / пол"
          value={`${Math.round(s.wallLuma * 255)} / ${Math.round(s.floorLuma * 255)}`}
          hint="средняя яркость из 255 — стена светлее"
          tone="ok"
        />
      </div>

      <div className="rounded-2xl border border-ink-700 bg-ink-900/70 p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="font-display text-lg text-bone-50">Проверки сборки</h3>
          <span className="font-mono text-xs text-moss-300">
            {grave.checks.filter((c) => c.ok).length}/{grave.checks.length} пройдено · node scripts/build-grave.mjs
          </span>
        </div>
        <ul className="mt-4 grid gap-2 md:grid-cols-2">
          {grave.checks.map((c) => (
            <li key={c.id} className="flex items-start gap-3 rounded-lg bg-ink-850/80 px-3 py-2">
              <span
                className={cn(
                  'mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-[11px] font-bold',
                  c.ok ? 'bg-moss-500/25 text-moss-300' : 'bg-red-500/20 text-red-300',
                )}
              >
                {c.ok ? '✓' : '✕'}
              </span>
              <span className="min-w-0">
                <span className="block text-sm text-bone-100">{c.label}</span>
                <span className="block font-mono text-[11px] text-bone-500">{c.detail}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <div className="rounded-2xl border border-ink-700 bg-ink-900/70 p-5">
          <h3 className="font-display text-lg text-bone-50">Палитра арены</h3>
          <p className="mt-1 text-xs text-bone-500">
            12 доминирующих цветов (k-means по готовой арене): тёмная земля, охра, оливковый мох, серый камень, кость.
          </p>
          <div className="mt-4 grid grid-cols-4 gap-2 sm:grid-cols-6">
            {grave.palette.map((p) => (
              <div key={p.hex} className="overflow-hidden rounded-lg border border-ink-700">
                <div className="h-14" style={{ background: p.hex }} />
                <div className="bg-ink-850 px-2 py-1.5">
                  <div className="font-mono text-[10px] uppercase text-bone-200">{p.hex}</div>
                  <div className="font-mono text-[10px] text-bone-500">{(p.share * 100).toFixed(1)}%</div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 flex h-3 overflow-hidden rounded-full border border-ink-700">
            {grave.palette.map((p) => (
              <div key={p.hex} style={{ background: p.hex, width: `${p.share * 100}%` }} />
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-ink-700 bg-ink-900/70 p-5">
          <h3 className="font-display text-lg text-bone-50">Состав арены</h3>
          <p className="mt-1 text-xs text-bone-500">Все 12 видов из перечня присутствуют на арене.</p>
          <ul className="mt-4 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {counts.map(({ t, n }) => (
              <li key={t.id} className="flex items-center gap-3 rounded-lg bg-ink-850/80 px-2.5 py-1.5">
                <span className="checker grid h-9 w-9 shrink-0 place-items-center overflow-hidden rounded-md">
                  <img src={spriteSrc(`grave_${t.id}_a`)} alt="" className="max-h-8 max-w-8 object-contain" />
                </span>
                <span className="min-w-0 flex-1 truncate text-sm text-bone-200">{t.ru}</span>
                <span className="font-mono text-xs text-moss-300">×{n}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="rounded-2xl border border-ink-700 bg-ink-900/70">
        <div className="flex flex-wrap items-end justify-between gap-2 px-5 pt-5">
          <div>
            <h3 className="font-display text-lg text-bone-50">Раскладка (layout.json)</h3>
            <p className="mt-1 text-xs text-bone-500">
              Координаты в пикселях арены {grave.arena.w}×{grave.arena.h}, x/y — центр спрайта. Игровая зона: x {grave.arena.playable.x0}–
              {grave.arena.playable.x1}, y {grave.arena.playable.y0}–{grave.arena.playable.y1}; всё снаружи — стена (коллизия).
            </p>
          </div>
        </div>
        <div className="scrollbar-thin mt-4 max-h-[420px] overflow-auto">
          <table className="w-full min-w-[640px] text-left text-xs">
            <thead className="sticky top-0 bg-ink-850 text-[10px] uppercase tracking-[0.16em] text-bone-500">
              <tr>
                <th className="px-5 py-2 font-semibold">Группа</th>
                <th className="px-3 py-2 font-semibold">Предмет</th>
                <th className="px-3 py-2 font-semibold">Спрайт</th>
                <th className="px-3 py-2 text-right font-semibold">x</th>
                <th className="px-3 py-2 text-right font-semibold">y</th>
                <th className="px-3 py-2 text-right font-semibold">w×h</th>
                <th className="px-3 py-2 text-right font-semibold">поворот</th>
                <th className="px-5 py-2 text-right font-semibold">отражение</th>
              </tr>
            </thead>
            <tbody className="font-mono text-bone-300">
              {grave.layout.map((l, i) => (
                <tr key={i} className="border-t border-ink-700/60 hover:bg-ink-800/60">
                  <td className="px-5 py-1.5 text-moss-300">{l.group}</td>
                  <td className="px-3 py-1.5 font-sans text-bone-200">{typeInfo(l.type).ru}</td>
                  <td className="px-3 py-1.5">{l.sprite}</td>
                  <td className="px-3 py-1.5 text-right">{l.x}</td>
                  <td className="px-3 py-1.5 text-right">{l.y}</td>
                  <td className="px-3 py-1.5 text-right">
                    {l.w}×{l.h}
                  </td>
                  <td className="px-3 py-1.5 text-right">{l.rotation}°</td>
                  <td className="px-5 py-1.5 text-right">{l.flipX ? 'да' : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
