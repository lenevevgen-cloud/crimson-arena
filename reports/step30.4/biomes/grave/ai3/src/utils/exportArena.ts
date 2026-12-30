import { ARENA, FLOOR, PLACEMENTS } from "@/data/props";

const load = (src: string) =>
  new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`image failed: ${src.slice(0, 40)}`));
    img.src = src;
  });

/** Composite floor + all placed props into one PNG and download it. */
export async function exportArena(masterSize = 1600): Promise<void> {
  const k = masterSize / ARENA;
  const canvas = document.createElement("canvas");
  canvas.width = masterSize;
  canvas.height = masterSize;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.imageSmoothingQuality = "high";

  ctx.drawImage(await load(FLOOR), 0, 0, masterSize, masterSize);

  const cache = new Map<string, HTMLImageElement>();
  for (const p of PLACEMENTS) {
    let img = cache.get(p.id);
    if (!img) {
      img = await load(p.sprite);
      cache.set(p.id, img);
    }
    const w = p.aspect >= 1 ? p.size * k : p.size * k * p.aspect;
    const h = p.aspect >= 1 ? (p.size * k) / p.aspect : p.size * k;
    ctx.save();
    ctx.translate(p.x * k, p.y * k);
    ctx.rotate((p.rot * Math.PI) / 180);
    if (p.flip) ctx.scale(-1, 1);
    ctx.drawImage(img, -w / 2, -h / 2, w, h);
    ctx.restore();
  }

  const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
  if (!blob) return;
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `grave_arena_${masterSize}.png`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 5000);
}
