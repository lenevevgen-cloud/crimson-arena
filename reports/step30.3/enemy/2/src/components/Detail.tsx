import { useCallback, useEffect, useMemo, useState } from "react";
import {
  X, Play, Pause, ChevronLeft, ChevronRight, Download, ImageDown,
  Copy, Check, Gauge, Heart, Sword, Wind, Skull,
} from "lucide-react";
import type { EnemyDef, Mode } from "../lib/types";
import { MODE_LABEL, frameCaption, framesOf } from "../lib/types";
import { AnimCanvas, SheetCanvas, exportSheet, exportIcon, type BgMode } from "./SpriteCanvas";

function StatBar({ label, value, icon }: { label: string; value: number; icon: React.ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-4 text-[#8a8474]">{icon}</span>
      <span className="w-16 text-[10px] uppercase tracking-widest text-[#8a8474]">{label}</span>
      <div className="flex gap-[3px]">
        {Array.from({ length: 10 }, (_, i) => (
          <span
            key={i}
            className={`h-2.5 w-[7px] ${i < value ? "bg-[#cf7048]" : "bg-[#2a2e3a]"}`}
          />
        ))}
      </div>
      <span className="text-[11px] text-[#d8cfb4]">{value}</span>
    </div>
  );
}

export default function Detail({ enemy, onClose }: { enemy: EnemyDef; onClose: () => void }) {
  const modes = useMemo(() => {
    const seen: Mode[] = [];
    for (const f of enemy.frames) if (!seen.includes(f.mode)) seen.push(f.mode);
    return seen;
  }, [enemy]);

  const [mode, setMode] = useState<Mode>("walk");
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [speed, setSpeed] = useState(170);
  const [scale, setScale] = useState(enemy.size > 100 ? 3 : 4);
  const [bg, setBg] = useState<BgMode>("dark");
  const [copied, setCopied] = useState<string | null>(null);

  const count = framesOf(enemy, mode).length;

  useEffect(() => {
    setMode(modes.includes("walk") ? "walk" : modes[0]);
    setFrame(0);
    setPlaying(true);
    setScale(enemy.size > 100 ? 3 : 4);
  }, [enemy, modes]);

  const step = useCallback(
    (d: number) => {
      setPlaying(false);
      setFrame((f) => (f + d + count) % count);
    },
    [count]
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowRight") step(1);
      if (e.key === "ArrowLeft") step(-1);
      if (e.key === " ") {
        e.preventDefault();
        setPlaying((p) => !p);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, step]);

  useEffect(() => {
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, []);

  const copyHex = (hex: string) => {
    navigator.clipboard?.writeText(hex);
    setCopied(hex);
    setTimeout(() => setCopied(null), 1200);
  };

  const cols = 5;
  const iconScale = Math.max(1, Math.round(160 / enemy.size));

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/80 p-3 backdrop-blur-sm sm:p-6"
      onClick={onClose}
    >
      <div
        className="pop-in relative my-auto w-full max-w-5xl border border-[#2a2e3a] bg-[#12141b] shadow-[0_0_0_1px_#0e1016,0_24px_80px_rgba(0,0,0,0.8)]"
        onClick={(e) => e.stopPropagation()}
      >
        {/* шапка */}
        <div className="flex items-start justify-between gap-4 border-b border-[#2a2e3a] bg-[#171a22] px-5 py-4">
          <div>
            <div className="mb-1 flex items-center gap-2 text-[10px] uppercase tracking-[0.25em] text-[#8a8474]">
              <span>{enemy.tier === "boss" ? "Босс · лист 128×128" : `Враг · лист ${enemy.size}×${enemy.size}`}</span>
              <span className="text-[#cf7048]">/</span>
              <span>{enemy.roleLabel}</span>
            </div>
            <h2 className="font-pixel text-lg text-[#f2ead2] sm:text-xl">{enemy.name}</h2>
            <p className="mt-1 text-sm text-[#a89f88]">{enemy.epithet}</p>
          </div>
          <button
            onClick={onClose}
            className="border border-[#2a2e3a] bg-[#101218] p-2 text-[#d8cfb4] transition-colors hover:border-[#cf7048] hover:text-[#cf7048]"
            aria-label="Закрыть"
          >
            <X size={18} />
          </button>
        </div>

        <div className="grid gap-0 lg:grid-cols-[1.15fr_1fr]">
          {/* левая колонка: превью и управление */}
          <div className="border-b border-[#2a2e3a] p-5 lg:border-b-0 lg:border-r">
            <div className="scanlines relative flex items-center justify-center border border-[#2a2e3a] bg-[#0d0f14] py-6">
              <AnimCanvas
                enemy={enemy}
                mode={mode}
                scale={scale}
                bg={bg}
                speed={speed}
                playing={playing}
                frame={frame}
                onFrame={setFrame}
              />
              <div className="absolute bottom-2 left-3 text-[10px] uppercase tracking-widest text-[#8a8474]">
                {MODE_LABEL[mode]} · кадр {frame + 1}/{count}
              </div>
              <div className="absolute right-3 top-2 text-[10px] uppercase tracking-widest text-[#8a8474]">
                {enemy.size}×{enemy.size}px
              </div>
            </div>

            {/* вкладки состояний */}
            <div className="mt-4 flex flex-wrap gap-1.5">
              {modes.map((m) => (
                <button
                  key={m}
                  onClick={() => {
                    setMode(m);
                    setFrame(0);
                  }}
                  className={`border px-3 py-1.5 text-[11px] uppercase tracking-widest transition-colors ${
                    mode === m
                      ? "border-[#cf7048] bg-[#a34a3a] text-[#f2ead2]"
                      : "border-[#2a2e3a] bg-[#101218] text-[#a89f88] hover:border-[#4a4f5e] hover:text-[#d8cfb4]"
                  }`}
                >
                  {MODE_LABEL[m]}
                </button>
              ))}
            </div>

            {/* транспорт */}
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <button
                onClick={() => setPlaying((p) => !p)}
                className="flex items-center gap-2 border border-[#2a2e3a] bg-[#101218] px-3 py-2 text-[11px] uppercase tracking-widest text-[#d8cfb4] transition-colors hover:border-[#cf7048] hover:text-[#cf7048]"
              >
                {playing ? <Pause size={14} /> : <Play size={14} />}
                {playing ? "Пауза" : "Пуск"}
              </button>
              <button
                onClick={() => step(-1)}
                className="border border-[#2a2e3a] bg-[#101218] p-2 text-[#d8cfb4] transition-colors hover:border-[#cf7048] hover:text-[#cf7048]"
                aria-label="Кадр назад"
              >
                <ChevronLeft size={14} />
              </button>
              <button
                onClick={() => step(1)}
                className="border border-[#2a2e3a] bg-[#101218] p-2 text-[#d8cfb4] transition-colors hover:border-[#cf7048] hover:text-[#cf7048]"
                aria-label="Кадр вперёд"
              >
                <ChevronRight size={14} />
              </button>
              <div className="flex items-center gap-2 text-[10px] uppercase tracking-widest text-[#8a8474]">
                <Gauge size={13} />
                <input
                  type="range"
                  min={60}
                  max={400}
                  step={10}
                  value={speed}
                  onChange={(e) => setSpeed(Number(e.target.value))}
                  className="w-24"
                />
                <span className="w-14 text-[#d8cfb4]">{speed} мс</span>
              </div>
            </div>

            {/* масштаб и фон */}
            <div className="mt-3 flex flex-wrap items-center gap-4">
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] uppercase tracking-widest text-[#8a8474]">Масштаб</span>
                {[2, 3, 4, 6].map((s) => (
                  <button
                    key={s}
                    onClick={() => setScale(s)}
                    className={`border px-2 py-1 text-[11px] transition-colors ${
                      scale === s
                        ? "border-[#cf7048] bg-[#a34a3a] text-[#f2ead2]"
                        : "border-[#2a2e3a] bg-[#101218] text-[#a89f88] hover:text-[#d8cfb4]"
                    }`}
                  >
                    ×{s}
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] uppercase tracking-widest text-[#8a8474]">Фон</span>
                {(
                  [
                    ["dark", "Тёмный"],
                    ["checker", "Прозрачный"],
                    ["grid", "Сетка"],
                  ] as [BgMode, string][]
                ).map(([b, label]) => (
                  <button
                    key={b}
                    onClick={() => setBg(b)}
                    className={`border px-2 py-1 text-[11px] transition-colors ${
                      bg === b
                        ? "border-[#cf7048] bg-[#a34a3a] text-[#f2ead2]"
                        : "border-[#2a2e3a] bg-[#101218] text-[#a89f88] hover:text-[#d8cfb4]"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* правая колонка: описание, статы, палитра, иконка */}
          <div className="flex flex-col gap-5 p-5">
            <p className="text-sm leading-relaxed text-[#c9c0a8]">{enemy.desc}</p>

            <div className="flex flex-col gap-2">
              <StatBar label="Здоровье" value={enemy.stats.hp} icon={<Heart size={13} />} />
              <StatBar label="Урон" value={enemy.stats.dmg} icon={<Sword size={13} />} />
              <StatBar label="Скорость" value={enemy.stats.spd} icon={<Wind size={13} />} />
              <StatBar label="Угроза" value={enemy.stats.threat} icon={<Skull size={13} />} />
            </div>

            <div>
              <div className="mb-2 text-[10px] uppercase tracking-[0.25em] text-[#8a8474]">
                Палитра · клик — копировать
              </div>
              <div className="flex flex-wrap gap-2">
                {enemy.palette.map((c) => (
                  <button
                    key={c.hex}
                    onClick={() => copyHex(c.hex)}
                    className="group flex items-center gap-2 border border-[#2a2e3a] bg-[#101218] py-1 pl-1 pr-2 transition-colors hover:border-[#4a4f5e]"
                    title={`${c.name} ${c.hex}`}
                  >
                    <span className="h-5 w-5 border border-black/60" style={{ background: c.hex }} />
                    <span className="text-[10px] uppercase tracking-wider text-[#a89f88]">{c.name}</span>
                    <span className="text-[10px] text-[#6e6858]">{c.hex}</span>
                    {copied === c.hex ? (
                      <Check size={11} className="text-[#85966a]" />
                    ) : (
                      <Copy size={11} className="text-[#6e6858] group-hover:text-[#d8cfb4]" />
                    )}
                  </button>
                ))}
              </div>
            </div>

            <div className="border border-[#2a2e3a] bg-[#0d0f14] p-3">
              <div className="mb-2 text-[10px] uppercase tracking-[0.25em] text-[#8a8474]">
                Иконка кодекса
              </div>
              <div className="flex items-end gap-4">
                <AnimCanvas enemy={enemy} mode="idle" scale={iconScale} bg="dark" speed={400} />
                <div className="flex flex-col items-center gap-1">
                  <AnimCanvas enemy={enemy} mode="idle" scale={1} displaySize={40} bg="dark" speed={400} />
                  <span className="text-[9px] uppercase tracking-widest text-[#6e6858]">40 px</span>
                </div>
                <p className="max-w-[180px] text-[11px] leading-relaxed text-[#8a8474]">
                  Чистый силуэт без фона-плитки. Читается при уменьшении до 40 px.
                </p>
              </div>
            </div>

            <div className="mt-auto flex flex-wrap gap-2">
              <button
                onClick={() => exportSheet(enemy, cols)}
                className="flex items-center gap-2 border border-[#cf7048] bg-[#a34a3a] px-3 py-2 text-[11px] uppercase tracking-widest text-[#f2ead2] transition-colors hover:bg-[#b85a40]"
              >
                <Download size={14} />
                Лист PNG
              </button>
              <button
                onClick={() => exportIcon(enemy)}
                className="flex items-center gap-2 border border-[#2a2e3a] bg-[#101218] px-3 py-2 text-[11px] uppercase tracking-widest text-[#d8cfb4] transition-colors hover:border-[#cf7048] hover:text-[#cf7048]"
              >
                <ImageDown size={14} />
                Иконка PNG
              </button>
            </div>
          </div>
        </div>

        {/* лист спрайтов */}
        <div className="border-t border-[#2a2e3a] bg-[#0d0f14] p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="text-[10px] uppercase tracking-[0.25em] text-[#8a8474]">
              Лист спрайтов · сетка кадров · вид сбоку 3/4
            </div>
            <div className="text-[10px] uppercase tracking-widest text-[#6e6858]">
              {enemy.frames.length} кадров
            </div>
          </div>
          <div className="overflow-x-auto pb-2">
            <SheetCanvas enemy={enemy} cols={cols} scale={2} bg="dark" />
            <div
              className="mt-2 grid gap-x-2 gap-y-1"
              style={{ gridTemplateColumns: `repeat(${cols}, ${enemy.size * 2}px)` }}
            >
              {enemy.frames.map((spec, i) => (
                <div key={i} className="text-[9px] leading-tight text-[#8a8474]">
                  {frameCaption(enemy, spec)}
                </div>
              ))}
            </div>
          </div>
          <p className="mt-2 text-[11px] leading-relaxed text-[#6e6858]">
            Кадры не повторяются между собой: ходьба — контакт правой / проход / контакт левой / проход,
            корпус поднимается на 1 px в проходах. Свет — сверху-слева, rim-light по освещённой кромке,
            AO по нижней, контактная тень под существом.
          </p>
        </div>
      </div>
    </div>
  );
}
