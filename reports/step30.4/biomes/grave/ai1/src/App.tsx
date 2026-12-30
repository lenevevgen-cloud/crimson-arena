import { useState, type PointerEvent } from "react";
import JSZip from "jszip";
import arena from "./assets/arena.png";
import floor from "./assets/floor.png";

const spriteFiles = import.meta.glob("./assets/sprites/*.png", { eager: true, import: "default" }) as Record<string, string>;
const silFiles = import.meta.glob("./assets/silhouettes/*.png", { eager: true, import: "default" }) as Record<string, string>;

const NAMES: Record<string, string> = {
  cross: "Крест каменный",
  celtic_cross: "Крест кельтский",
  headstone: "Скруглённая плита",
  old_headstone: "Старая плита",
  slab: "Надгробная плита лежачая",
  fallen_slab: "Расколотая лежачая плита",
  broken: "Сломанное надгробие",
  obelisk: "Обелиск",
  sarcophagus: "Саркофаг каменный",
  fence: "Секция кованой ограды",
  bent_fence: "Погнутая ограда",
  skull: "Череп в земле",
  bones: "Россыпь костей",
  root: "Сухой корень",
  bush: "Увядший куст",
  lantern: "Кладбищенский фонарь",
};

const props = Object.keys(NAMES).map((id) => ({
  id,
  name: NAMES[id],
  sprite: spriteFiles[`./assets/sprites/${id}.png`],
  sil: silFiles[`./assets/silhouettes/${id}.png`],
}));

const SIZE = 1152;
const HERO = 68;
const TABS = ["Арена", "Фон без предметов", "Спрайты", "Силуэты"] as const;

const btn = "rounded border border-stone-600 px-3 py-1.5 text-sm hover:bg-stone-800 cursor-pointer";

async function downloadZip() {
  const zip = new JSZip();
  const add = async (path: string, url: string) => zip.file(path, await (await fetch(url)).blob());
  await add("arena.png", arena);
  await add("floor_walls.png", floor);
  for (const p of props) {
    await add(`sprites/${p.id}.png`, p.sprite);
    await add(`silhouettes/${p.id}.png`, p.sil);
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await zip.generateAsync({ type: "blob" }));
  a.download = "grave_biome.zip";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function MapView({ src, file }: { src: string; file: string }) {
  const [full, setFull] = useState(false);
  const [hero, setHero] = useState(false);
  const [pos, setPos] = useState({ x: 50, y: 50 });

  const move = (e: PointerEvent<HTMLDivElement>) => {
    if (!hero) return;
    const r = e.currentTarget.getBoundingClientRect();
    setPos({ x: ((e.clientX - r.left) / r.width) * 100, y: ((e.clientY - r.top) / r.height) * 100 });
  };

  return (
    <div>
      <div className="mb-3 flex flex-wrap justify-center gap-2">
        <button className={btn} onClick={() => setFull(!full)}>
          {full ? "Вписать в экран" : "Масштаб 1:1"}
        </button>
        <button className={btn} onClick={() => setHero(!hero)}>
          {hero ? "Убрать героя" : "Показать героя 68 px"}
        </button>
        <a className={btn} href={src} download={file}>Скачать PNG</a>
      </div>
      <div className="overflow-auto">
        <div
          className="relative mx-auto"
          style={{ width: full ? SIZE : "min(100%, 88vh)" }}
          onPointerMove={move}
          onPointerDown={move}
        >
          <img src={src} alt={file} className="block w-full" draggable={false} />
          {hero && (
            <div
              className="pointer-events-none absolute aspect-square -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-sky-300 bg-sky-400/20"
              style={{ width: `${(HERO / SIZE) * 100}%`, left: `${pos.x}%`, top: `${pos.y}%` }}
            />
          )}
        </div>
      </div>
    </div>
  );
}

function Grid({ silhouettes }: { silhouettes: boolean }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {props.map((p) => {
        const src = silhouettes ? p.sil : p.sprite;
        return (
          <a
            key={p.id}
            href={src}
            download={`${p.id}${silhouettes ? "_silhouette" : ""}.png`}
            className="group rounded-lg border border-stone-800 p-2 hover:border-stone-500"
          >
            <div
              className="relative flex h-40 items-center justify-center rounded"
              style={
                silhouettes
                  ? { background: "#b8b4a8" }
                  : { background: "repeating-conic-gradient(#3a372f 0 25%, #2d2b25 0 50%) 0 0 / 20px 20px" }
              }
            >
              <img
                src={src}
                alt={p.name}
                onLoad={(e) => {
                  const i = e.currentTarget;
                  i.nextElementSibling!.textContent = `${i.naturalWidth}×${i.naturalHeight} px`;
                }}
              />
              <span className="absolute right-1 bottom-1 rounded bg-black/60 px-1 text-[10px] text-stone-300" />
            </div>
            <div className="mt-2 text-sm">{p.name}</div>
            <div className="text-xs text-stone-500 group-hover:text-stone-300">{p.id}.png · скачать</div>
          </a>
        );
      })}
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Арена");
  return (
    <main className="min-h-screen bg-[#111214] px-3 py-5 text-stone-300">
      <div className="mx-auto max-w-6xl">
        <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h1 className="font-serif text-2xl text-stone-100">Grave · арена-кладбище</h1>
          <button className={btn} onClick={downloadZip}>Скачать все ассеты (ZIP)</button>
        </header>
        <nav className="mb-4 flex flex-wrap gap-2">
          {TABS.map((t) => (
            <button key={t} onClick={() => setTab(t)} className={`${btn} ${tab === t ? "bg-stone-700 text-white" : ""}`}>
              {t}
            </button>
          ))}
        </nav>
        {tab === "Арена" && <MapView key="a" src={arena} file="arena.png" />}
        {tab === "Фон без предметов" && <MapView key="f" src={floor} file="floor_walls.png" />}
        {tab === "Спрайты" && <Grid silhouettes={false} />}
        {tab === "Силуэты" && <Grid silhouettes />}
      </div>
    </main>
  );
}
