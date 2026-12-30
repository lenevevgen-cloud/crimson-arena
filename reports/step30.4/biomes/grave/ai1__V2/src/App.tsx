import { useState, type PointerEvent } from "react";
import JSZip from "jszip";
import arena from "./assets/arena.png";
import floor from "./assets/floor.png";
import collision from "./assets/collision.png";
import layout from "./assets/layout.json";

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
  broken_b: "Сломанное надгробие 2",
  obelisk_b: "Обелиск 2",
  sarcophagus_b: "Саркофаг 2",
  lantern_b: "Фонарь 2",
  skull_b: "Череп в земле 2",
  bones_b: "Россыпь костей 2",
  root_b: "Сухой корень 2",
  bush_b: "Увядший куст 2",
};

const props = Object.keys(NAMES).map((id) => ({
  id,
  name: NAMES[id],
  sprite: spriteFiles[`./assets/sprites/${id}.png`],
  sil: silFiles[`./assets/silhouettes/${id}.png`],
}));

const { w: WIDTH, h: HEIGHT } = layout.canvas;
const HERO = 68;
const TABS = ["Арена", "Фон без предметов", "Спрайты", "Силуэты"] as const;

const btn = "rounded border border-stone-600 px-3 py-1.5 text-sm hover:bg-stone-800 cursor-pointer";

async function downloadZip() {
  const zip = new JSZip();
  const add = async (path: string, url: string) => zip.file(path, await (await fetch(url)).blob());
  await add("arena.png", arena);
  await add("floor_walls.png", floor);
  await add("collision.png", collision);
  zip.file("layout.json", JSON.stringify(layout, null, 2));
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
  const [hero, setHero] = useState(true);
  const [pos, setPos] = useState({ x: WIDTH / 2, y: HEIGHT / 2 });

  // перетаскивание героя; центр не заходит в стены (маска коллизий)
  const drag = (e: PointerEvent<HTMLDivElement>) => {
    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
    const r = e.currentTarget.parentElement!.getBoundingClientRect();
    const f = layout.field, half = HERO / 2;
    const clamp = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v));
    setPos({
      x: clamp(((e.clientX - r.left) / r.width) * WIDTH, f.x0 + half, f.x1 - half),
      y: clamp(((e.clientY - r.top) / r.height) * HEIGHT, f.y0 + half, f.y1 - half),
    });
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
        <a className={btn} href={collision} download="collision.png">Маска коллизий</a>
      </div>
      <div className="overflow-auto">
        <div
          className="relative mx-auto"
          style={{ width: full ? WIDTH : "100%" }}
        >
          <img src={src} alt={file} className="block w-full" draggable={false} />
          {hero && (
            <div
              onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
              onPointerMove={drag}
              className="absolute aspect-square -translate-x-1/2 -translate-y-1/2 cursor-grab touch-none active:cursor-grabbing rounded-full border-2 border-sky-300 bg-sky-400/20"
              style={{ width: `${(HERO / WIDTH) * 100}%`, left: `${(pos.x / WIDTH) * 100}%`, top: `${(pos.y / HEIGHT) * 100}%` }}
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
