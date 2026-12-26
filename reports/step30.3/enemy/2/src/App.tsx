import { useMemo, useState } from "react";
import { Search, ArrowUpDown, BookOpen, Layers, Skull, ChevronRight } from "lucide-react";
import { ENEMIES } from "./lib/enemies";
import { BOSSES } from "./lib/bosses";
import type { EnemyDef } from "./lib/types";
import { ROLE_LABEL } from "./lib/types";
import { AnimCanvas } from "./components/SpriteCanvas";
import Detail from "./components/Detail";

const ALL = [...ENEMIES, ...BOSSES];
const PARADE_IDS = ["zombie", "sprinter", "wasp", "serpentine", "tank", "bomber", "collector", "spitter"];

function ThreatPips({ value }: { value: number }) {
  return (
    <div className="flex gap-[2px]" title={`Угроза ${value}/10`}>
      {Array.from({ length: 10 }, (_, i) => (
        <span key={i} className={`h-2 w-[5px] ${i < value ? "bg-[#a34a3a]" : "bg-[#2a2e3a]"}`} />
      ))}
    </div>
  );
}

function EnemyCard({
  enemy,
  index,
  onOpen,
  boss = false,
}: {
  enemy: EnemyDef;
  index: number;
  onOpen: (e: EnemyDef) => void;
  boss?: boolean;
}) {
  return (
    <button
      onClick={() => onOpen(enemy)}
      className={`group relative flex flex-col border bg-[#12141b] text-left transition-all duration-200 hover:-translate-y-1 ${
        boss
          ? "border-[#5c2e24] hover:border-[#a34a3a] hover:shadow-[0_12px_40px_rgba(163,74,46,0.15)]"
          : "border-[#2a2e3a] hover:border-[#4a4f5e] hover:shadow-[0_12px_40px_rgba(0,0,0,0.5)]"
      }`}
    >
      <div className="flex items-center justify-between border-b border-[#23262f] px-3 py-2">
        <span className="font-pixel text-[9px] text-[#6e6858]">
          {String(index + 1).padStart(2, "0")}
        </span>
        <span
          className={`text-[9px] uppercase tracking-[0.2em] ${
            boss ? "text-[#cf7048]" : "text-[#8a8474]"
          }`}
        >
          {boss ? "Босс" : enemy.roleLabel}
        </span>
      </div>

      <div className="scanlines relative flex items-center justify-center bg-[#0d0f14] py-4">
        <AnimCanvas
          enemy={enemy}
          mode="walk"
          scale={boss ? 1.5 : 3}
          bg="dark"
          speed={boss ? 220 : 170}
          className="transition-transform duration-200 group-hover:scale-[1.04]"
        />
      </div>

      <div className="flex flex-1 flex-col gap-1.5 px-3 py-3">
        <div className="flex items-baseline justify-between gap-2">
          <h3 className="font-pixel text-[11px] leading-relaxed text-[#f2ead2]">{enemy.name}</h3>
          <span className="shrink-0 text-[9px] text-[#6e6858]">{enemy.size}×{enemy.size}</span>
        </div>
        <p className="text-[11px] text-[#a89f88]">{enemy.epithet}</p>
        <div className="mt-auto flex items-center justify-between pt-1">
          <ThreatPips value={enemy.stats.threat} />
          <span className="flex items-center gap-1 text-[10px] uppercase tracking-widest text-[#8a8474] transition-colors group-hover:text-[#cf7048]">
            Лист <ChevronRight size={12} />
          </span>
        </div>
      </div>
    </button>
  );
}

export default function App() {
  const [query, setQuery] = useState("");
  const [role, setRole] = useState<string>("all");
  const [tier, setTier] = useState<"all" | "common" | "boss">("all");
  const [sort, setSort] = useState<"threat" | "name" | "speed">("threat");
  const [selected, setSelected] = useState<EnemyDef | null>(null);

  const roles = useMemo(() => {
    const set = new Set<string>();
    ALL.forEach((e) => set.add(e.role));
    return [...set];
  }, []);

  const filtered = useMemo(() => {
    let list = ALL.filter((e) => {
      if (tier !== "all" && e.tier !== tier) return false;
      if (role !== "all" && e.role !== role) return false;
      if (query) {
        const q = query.toLowerCase();
        const hay = `${e.name} ${e.epithet} ${e.roleLabel}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    list = [...list].sort((a, b) => {
      if (sort === "threat") return b.stats.threat - a.stats.threat || b.stats.hp - a.stats.hp;
      if (sort === "speed") return b.stats.spd - a.stats.spd;
      return a.name.localeCompare(b.name, "ru");
    });
    return list;
  }, [query, role, tier, sort]);

  const commons = filtered.filter((e) => e.tier === "common");
  const bosses = filtered.filter((e) => e.tier === "boss");
  const parade = PARADE_IDS.map((id) => ALL.find((e) => e.id === id)!).filter(Boolean);

  return (
    <div className="min-h-screen">
      {/* ---------- шапка ---------- */}
      <header className="sticky top-0 z-40 border-b border-[#23262f] bg-[#0a0b10]/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center border border-[#a34a3a] bg-[#a34a3a]/15">
              <Skull size={18} className="text-[#cf7048]" />
            </div>
            <div>
              <div className="font-pixel text-[11px] text-[#f2ead2]">BESTIARY.EXE</div>
              <div className="text-[9px] uppercase tracking-[0.3em] text-[#6e6858]">
                survivors-рогалик · кодекс врагов
              </div>
            </div>
          </div>
          <div className="hidden items-center gap-5 text-[10px] uppercase tracking-widest text-[#8a8474] sm:flex">
            <span>
              <span className="text-[#f2ead2]">{ENEMIES.length}</span> видов
            </span>
            <span>
              <span className="text-[#cf7048]">{BOSSES.length}</span> боссов
            </span>
            <span>
              <span className="text-[#f2ead2]">{ALL.reduce((s, e) => s + e.frames.length, 0)}</span> кадров
            </span>
            <span className="blink text-[#85966a]">● запись активна</span>
          </div>
        </div>
      </header>

      {/* ---------- hero ---------- */}
      <section className="border-b border-[#23262f]">
        <div className="mx-auto max-w-7xl px-4 pb-6 pt-10 sm:px-6">
          <div className="rise-in">
            <div className="mb-3 text-[10px] uppercase tracking-[0.35em] text-[#cf7048]">
              Топ-даун пиксель-арт · вид сбоку 3/4 · пререндер-объём конца 90-х
            </div>
            <h1 className="font-pixel text-2xl leading-snug text-[#f2ead2] sm:text-4xl">
              КОДЕКС
              <br />
              ВРАГОВ
            </h1>
            <p className="mt-4 max-w-2xl text-sm leading-relaxed text-[#a89f88]">
              13 обычных врагов и 5 боссов для тёмного экшн-рогалика в жанре survivors.
              Один главный свет сверху-слева, 2–3 ступени светотени, rim-light по освещённой
              кромке, AO по нижней, мягкая контактная тень под существом. Никакого белого
              контура, плоских заливок и глоу — только тёмный ink и приглушённые землистые тона.
            </p>
          </div>
        </div>

        {/* парад спрайтов */}
        <div className="relative overflow-hidden border-t border-[#23262f] bg-[#0d0f14]">
          <div className="marquee-track flex w-max items-end px-5 py-4">
            {[...parade, ...parade].map((e, i) => (
              <div key={`${e.id}-${i}`} className="mr-10 flex flex-col items-center gap-1">
                <AnimCanvas enemy={e} mode="walk" scale={2} bg="dark" speed={170} />
                <span className="text-[9px] uppercase tracking-widest text-[#6e6858]">{e.name}</span>
              </div>
            ))}
          </div>
          <div className="pointer-events-none absolute inset-y-0 left-0 w-24 bg-gradient-to-r from-[#0a0b10] to-transparent" />
          <div className="pointer-events-none absolute inset-y-0 right-0 w-24 bg-gradient-to-l from-[#0a0b10] to-transparent" />
        </div>
      </section>

      {/* ---------- фильтры ---------- */}
      <section className="mx-auto max-w-7xl px-4 pt-8 sm:px-6">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              onClick={() => setRole("all")}
              className={`border px-3 py-1.5 text-[11px] uppercase tracking-widest transition-colors ${
                role === "all"
                  ? "border-[#cf7048] bg-[#a34a3a] text-[#f2ead2]"
                  : "border-[#2a2e3a] bg-[#12141b] text-[#a89f88] hover:text-[#d8cfb4]"
              }`}
            >
              Все роли
            </button>
            {roles.map((r) => (
              <button
                key={r}
                onClick={() => setRole(r)}
                className={`border px-3 py-1.5 text-[11px] uppercase tracking-widest transition-colors ${
                  role === r
                    ? "border-[#cf7048] bg-[#a34a3a] text-[#f2ead2]"
                    : "border-[#2a2e3a] bg-[#12141b] text-[#a89f88] hover:text-[#d8cfb4]"
                }`}
              >
                {ROLE_LABEL[r] ?? r}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-2 border border-[#2a2e3a] bg-[#12141b] px-3 py-1.5">
              <Search size={14} className="text-[#6e6858]" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="поиск по имени…"
                className="w-40 bg-transparent text-sm text-[#d8cfb4] outline-none placeholder:text-[#6e6858]"
              />
            </div>
            <div className="flex border border-[#2a2e3a] bg-[#12141b]">
              {(
                [
                  ["all", "Все"],
                  ["common", "Обычные"],
                  ["boss", "Боссы"],
                ] as const
              ).map(([t, label]) => (
                <button
                  key={t}
                  onClick={() => setTier(t)}
                  className={`px-3 py-1.5 text-[11px] uppercase tracking-widest transition-colors ${
                    tier === t ? "bg-[#a34a3a] text-[#f2ead2]" : "text-[#a89f88] hover:text-[#d8cfb4]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-2 border border-[#2a2e3a] bg-[#12141b] px-3 py-1.5">
              <ArrowUpDown size={13} className="text-[#6e6858]" />
              <select
                value={sort}
                onChange={(e) => setSort(e.target.value as typeof sort)}
                className="bg-transparent text-[11px] uppercase tracking-widest text-[#d8cfb4] outline-none"
              >
                <option value="threat" className="bg-[#12141b]">По угрозе</option>
                <option value="speed" className="bg-[#12141b]">По скорости</option>
                <option value="name" className="bg-[#12141b]">По имени</option>
              </select>
            </div>
          </div>
        </div>

        <div className="mt-3 text-[10px] uppercase tracking-widest text-[#6e6858]">
          Найдено: {filtered.length} из {ALL.length}
        </div>
      </section>

      {/* ---------- обычные враги ---------- */}
      {commons.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 pt-6 sm:px-6">
          <div className="mb-4 flex items-center gap-3">
            <BookOpen size={15} className="text-[#cf7048]" />
            <h2 className="font-pixel text-[12px] text-[#f2ead2]">ОБЫЧНЫЕ ВРАГИ</h2>
            <div className="h-px flex-1 bg-[#23262f]" />
            <span className="text-[10px] uppercase tracking-widest text-[#6e6858]">
              idle 2 · ходьба 4 · атака 3
            </span>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {commons.map((e, i) => (
              <EnemyCard key={e.id} enemy={e} index={i} onOpen={setSelected} />
            ))}
          </div>
        </section>
      )}

      {/* ---------- боссы ---------- */}
      {bosses.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 pt-12 sm:px-6">
          <div className="mb-4 flex items-center gap-3">
            <Skull size={15} className="text-[#a34a3a]" />
            <h2 className="font-pixel text-[12px] text-[#f2ead2]">БОССЫ · 128×128</h2>
            <div className="h-px flex-1 bg-[#23262f]" />
            <span className="text-[10px] uppercase tracking-widest text-[#6e6858]">
              телеграф · 2 атаки
            </span>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
            {bosses.map((e, i) => (
              <EnemyCard key={e.id} enemy={e} index={i} onOpen={setSelected} boss />
            ))}
          </div>
        </section>
      )}

      {filtered.length === 0 && (
        <div className="mx-auto max-w-7xl px-4 py-20 text-center sm:px-6">
          <p className="font-pixel text-[11px] text-[#8a8474]">НИЧЕГО НЕ НАЙДЕНО</p>
          <p className="mt-2 text-sm text-[#6e6858]">Попробуйте другой запрос или сбросьте фильтры.</p>
        </div>
      )}

      {/* ---------- канон стиля ---------- */}
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-16 sm:px-6">
        <div className="border border-[#2a2e3a] bg-[#12141b]">
          <div className="flex items-center gap-3 border-b border-[#2a2e3a] px-5 py-3">
            <Layers size={15} className="text-[#cf7048]" />
            <h2 className="font-pixel text-[11px] text-[#f2ead2]">КАНОН СТИЛЯ</h2>
            <span className="ml-auto text-[9px] uppercase tracking-widest text-[#6e6858]">
              повторять в каждой генерации
            </span>
          </div>
          <div className="grid gap-px bg-[#23262f] sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Свет", "Один главный источник сверху-слева. 2–3 ступени светотени на каждом объёме, затенение по нижней кромке форм (AO)."],
              ["Контур", "Тёмный черно-синий ink и тёмно-серый. Белого контура нет. Тонкий rim-light только на освещённой стороне."],
              ["Цвет", "Приглушённые землистые, костяные и багрово-коралловые тона. Нет неоновым оттенкам и глоу."],
              ["Силуэт", "Читается на тёмном фоне и в толпе: преувеличенные глотка, когти, жало, мешок. Пропорции пухлые, как у Brotato."],
              ["Тень", "Мягкая контактная тень строго под существом. У летающих — заметно меньше самой фигуры."],
              ["Кадры", "Idle 2, ходьба 4 (контакт/проход/контакт/проход, +1 px в проходах), атака 2–3. Кадры не повторяются и не зеркалятся."],
              ["Иконка", "Тот же враг крупно, чистый силуэт, квадратная компоновка, без фона-плитки. Читается при 40 px."],
              ["Подпись", "Имя врага, номер кадра и состояние — на каждом листе спрайтов."],
            ].map(([title, text]) => (
              <div key={title} className="bg-[#12141b] p-4">
                <div className="mb-1.5 font-pixel text-[9px] text-[#cf7048]">{title}</div>
                <p className="text-[12px] leading-relaxed text-[#a89f88]">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="border-t border-[#23262f] py-6">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 text-[10px] uppercase tracking-widest text-[#6e6858] sm:flex-row sm:px-6">
          <span>BESTIARY.EXE · все спрайты отрисованы кодом на canvas</span>
          <span>0 картинок · 0 нейросетей · 100% пикселей</span>
        </div>
      </footer>

      {selected && <Detail enemy={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}
