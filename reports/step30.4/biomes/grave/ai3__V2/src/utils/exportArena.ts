import { ARENA_H, ARENA_W, FLOOR, PLACEMENTS } from "@/data/props";

const load = (src: string) =>
  new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`image failed: ${src.slice(0, 40)}`));
    img.src = src;
  });

/** Composite floor + all placed props into one PNG and download it. */
export async function exportArena(scale = 2): Promise<void> {
  const w = ARENA_W * scale;
  const h = ARENA_H * scale;
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.imageSmoothingQuality = "high";

  ctx.drawImage(await load(FLOOR), 0, 0, w, h);

  const cache = new Map<string, HTMLImageElement>();
  for (const p of PLACEMENTS) {
    let img = cache.get(p.id);
    if (!img) {
      img = await load(p.sprite);
      cache.set(p.id, img);
    }
    const pw = (p.aspect >= 1 ? p.size : p.size * p.aspect) * scale;
    const ph = (p.aspect >= 1 ? p.size / p.aspect : p.size) * scale;
    ctx.save();
    ctx.translate(p.x * scale, p.y * scale);
    ctx.rotate((p.rot * Math.PI) / 180);
    if (p.flip) ctx.scale(-1, 1);
    ctx.drawImage(img, -pw / 2, -ph / 2, pw, ph);
    ctx.restore();
  }

  const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
  if (!blob) return;
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `grave_arena_${w}x${h}.png`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 5000);
}
