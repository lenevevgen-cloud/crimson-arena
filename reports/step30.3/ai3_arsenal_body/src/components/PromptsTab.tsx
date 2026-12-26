import { useState } from 'react';
import { Check, Copy, Download, FileJson, Package } from 'lucide-react';
import { CLASSES } from '../art/meta';
import { battlePrompt, portraitPrompt, allPromptsMarkdown, backgroundPrompt, buildManifest } from '../art/prompts';
import { SpriteCanvas } from './SpriteCanvas';
import { copyText, downloadText } from '../utils/export';

export function PromptsTab({
  onDownloadZip,
  zipBusy,
  zipPct,
  zipStage,
}: {
  onDownloadZip: () => void;
  zipBusy: boolean;
  zipPct: number;
  zipStage: string;
}) {
  const [copied, setCopied] = useState<string | null>(null);

  const doCopy = async (key: string, text: string) => {
    if (await copyText(text)) {
      setCopied(key);
      setTimeout(() => setCopied(null), 1700);
    }
  };

  const fileTree = [
    'ashfall_arena_pixel_art_pack.zip',
    '├─ battle_64x64/            (8 PNG: 4 класса × база/премиум, 64×64, alpha)',
    '├─ portraits_192x192/      (8 PNG: 4 класса × база/премиум, 192×192, alpha)',
    '├─ background/',
    '│  └─ menu_background_960x640.png   (чистый фон: без огня, персонажей, #000000)',
    '├─ prompts/',
    '│  └─ prompts_all_filled.md (все 17 промптов с заполненными классами и деталями)',
    '├─ manifest.json           (палитра, координаты 14 деталей, слоты посадки, аудиты)',
    '└─ README.md               (как ставить спрайты и где рисовать костёр)',
  ].join('\n');

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <div className="panel flex flex-col justify-between rounded-lg p-5 xl:col-span-7">
          <div>
            <div className="font-mono text-[11px] uppercase tracking-widest text-[#f2a25c]">Готовый ассет-пак для репозитория</div>
            <h2 className="mt-1 font-display text-xl font-bold text-[#efeaf6]">Скачать все ассеты одним ZIP</h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#b8b2c8]">
              Архив собирается прямо в браузере из тех самых попиксельных буферов, которые вы видите на превью: без сглаживания, без чистого чёрного, с бинарной прозрачностью и ровно на заданной сетке.
            </p>
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <button
              onClick={onDownloadZip}
              disabled={zipBusy}
              className="btn-primary relative flex items-center gap-2 overflow-hidden rounded-md px-5 py-3 text-sm"
            >
              <Package size={18} />
              {zipBusy ? `${zipStage} (${Math.round(zipPct)}%)` : 'Скачать полный пак (.zip)'}
            </button>
            <button
              onClick={() => downloadText(allPromptsMarkdown(), 'prompts_all_filled.md')}
              className="btn-ghost flex items-center gap-2 rounded-md px-4 py-3 text-sm"
            >
              <Download size={16} /> Только промпты (.md)
            </button>
            <button
              onClick={() => downloadText(JSON.stringify(buildManifest(), null, 2), 'manifest.json', 'application/json;charset=utf-8')}
              className="btn-ghost flex items-center gap-2 rounded-md px-4 py-3 text-sm"
            >
              <FileJson size={16} /> manifest.json
            </button>
          </div>
          {zipBusy && (
            <div className="mt-4 h-1.5 w-full overflow-hidden rounded-full bg-[#141018]">
              <div className="h-full bg-gradient-to-r from-[#e2653f] to-[#f2a25c] transition-all" style={{ width: `${zipPct}%` }} />
            </div>
          )}
        </div>

        <div className="panel rounded-lg p-5 xl:col-span-5">
          <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-widest text-[#9fd8f0]">Структура архива</div>
          <pre className="overflow-x-auto rounded bg-[#141018] p-3 font-mono text-[10.5px] leading-relaxed text-[#c8d3f5]">{fileTree}</pre>
        </div>
      </div>

      {/* Per-class prompt grids */}
      {CLASSES.map((m) => (
        <div key={m.id} className="panel rounded-lg p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="rounded border border-[#2a2432]" style={{ backgroundColor: '#141018' }}>
                <SpriteCanvas classId={m.id} size={56} bgMode="floor" />
              </div>
              <div>
                <h3 className="font-display text-base font-bold text-[#efeaf6]">
                  {m.name} <span className="font-mono text-xs font-normal text-[#9fd8f0]">/ {m.enName}</span>
                </h3>
                <p className="text-xs text-[#a9a2ba]">
                  {m.roleRu} · {m.weaponRu} · 14 деталей в каждом промпте
                </p>
              </div>
            </div>
            <button
              onClick={() => {
                const md = [
                  `# ${m.name} (${m.enName})`,
                  '',
                  '## 14 details',
                  ...m.details.map((d, i) => `${i + 1}. ${d.name}`),
                  '',
                  '## 64 base', '```', battlePrompt(m, false), '```',
                  '## 64 premium', '```', battlePrompt(m, true), '```',
                  '## 192 base', '```', portraitPrompt(m, false), '```',
                  '## 192 premium', '```', portraitPrompt(m, true), '```',
                ].join('\n');
                downloadText(md, `prompts_${m.id}.md`);
              }}
              className="btn-ghost flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs"
            >
              <Download size={13} /> Все 4 промпта класса (.md)
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            {(
              [
                [`${m.enName} · Бой 64×64 (база)`, battlePrompt(m, false)],
                [`${m.enName} · Бой 64×64 (премиум)`, battlePrompt(m, true)],
                [`${m.enName} · Портрет 192×192 (база)`, portraitPrompt(m, false)],
                [`${m.enName} · Портрет 192×192 (премиум)`, portraitPrompt(m, true)],
              ] as const
            ).map(([title, text]) => {
              const key = `${m.id}:${title}`;
              return (
                <div key={title} className="flex flex-col rounded-md border border-[#2a2432] bg-[#141018]">
                  <div className="flex items-center justify-between border-b border-[#2a2432] px-3 py-2">
                    <span className={`font-mono text-xs font-semibold ${title.includes('премиум') ? 'text-[#d4a437]' : 'text-[#9fd8f0]'}`}>
                      {title}
                    </span>
                    <button
                      onClick={() => doCopy(key, text)}
                      className="btn-ghost flex items-center gap-1 rounded px-2 py-1 text-[11px]"
                    >
                      {copied === key ? <Check size={11} className="text-[#9fd8f0]" /> : <Copy size={11} />}
                      {copied === key ? 'Скопировано' : 'Копировать'}
                    </button>
                  </div>
                  <pre className="max-h-52 overflow-auto whitespace-pre-wrap p-3 text-[11px] leading-relaxed text-[#cfc9dc]">{text}</pre>
                </div>
              );
            })}
          </div>
        </div>
      ))}

      <div className="panel rounded-lg p-5">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="font-display text-sm font-bold">Фон меню 960×640</h3>
          <button onClick={() => doCopy('bg-ptab', backgroundPrompt())} className="btn-ghost flex items-center gap-1.5 rounded px-3 py-1 text-xs">
            {copied === 'bg-ptab' ? <Check size={12} /> : <Copy size={12} />}
            {copied === 'bg-ptab' ? 'Скопировано' : 'Копировать промпт фона'}
          </button>
        </div>
        <pre className="whitespace-pre-wrap rounded bg-[#141018] p-3 text-[11px] leading-relaxed text-[#cfc9dc]">{backgroundPrompt()}</pre>
      </div>
    </div>
  );
}
