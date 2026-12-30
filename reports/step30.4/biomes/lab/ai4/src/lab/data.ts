// Data layer for the BIOM LAB viewer.
// The page renders strictly from the files produced by `node scripts/build-lab.mjs`
// (public/lab/*). Download anchors point at the original PNG/JSON artifacts as-is.
import { useEffect, useState } from "react";

export const BASE = (import.meta as unknown as { env: { BASE_URL?: string } }).env?.BASE_URL || "/";
export const labUrl = (file: string) => `${BASE}lab/${file}`;

export interface Footprint { cx: number; cy: number; rx: number; ry: number }
export interface Group { id: string; title: string; items: string[] }
export interface Placement {
  id: string;
  type: number;
  variant: "a" | "b" | string;
  name: string;
  slug: string;
  file: string;
  silhouette: string;
  x: number; y: number; w: number; h: number;
  group: string;
  footprint: Footprint;
  source?: "ai-cut" | "procedural-fallback" | string;
}
export interface CenterFree { x: number; y: number; w: number; h: number; areaPct: number }
export interface LayoutJson {
  schema: string;
  generatedAt: string;
  canvas: { width: number; height: number; coordinateSpace?: string };
  floor: { width: number; height: number; file: string; arenaBacking?: string; overscan?: number };
  wall: { band: number; mask: string; collision: string };
  centerFree: CenterFree;
  hero: { size: number; x: number; y: number };
  groups: Group[];
  sprites: Placement[];
}
export interface Check { id: string; label: string; pass: boolean; value?: string; violations?: string[] }
export interface MetricsJson {
  generatedAt: string;
  arena: { width: number; height: number; file: string };
  floor: { width: number; height: number; file: string; format?: string };
  sprites: { total: number; types: number; variantsPerType: number; placed: number; format?: string };
  silhouettes?: { total: number; format?: string };
  hero: { displayPx: number; nativePx?: number; file?: string };
  centerFree: CenterFree & { centerSpritePixels?: number; centerFillPct?: number; glowPixels?: number; glowPct?: number };
  orange: { pixels: number; pct: number; limitPct: number; pass: boolean };
  toneSpread: { lumaMean: number; lumaStd: number; p05: number; p95: number; spread: number };
  toneSpreadFloor?: { lumaMean: number; lumaStd: number; p05: number; p95: number; spread: number };
  checks: Check[];
  spriteSource?: {
    mode: string;
    aiCutSlots: number;
    proceduralFallbackSlots: number;
    authorSheetsDir: string;
    presentSheets: string[];
    waitingSheets: string[];
    cutoutRecipe: string;
    audit: Array<Record<string, number | string>>;
  };
  contactSheets?: { all: string; aiOnly: string | null; note: string };
  warnings?: string[];
}

interface LabData { layout: LayoutJson | null; metrics: MetricsJson | null; error: string | null; loading: boolean }

export function useLabData(): LabData {
  const [layout, setLayout] = useState<LayoutJson | null>(null);
  const [metrics, setMetrics] = useState<MetricsJson | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const [lr, mr] = await Promise.all([
          fetch(labUrl("layout.json")),
          fetch(labUrl("metrics.json")),
        ]);
        if (!lr.ok || !mr.ok) throw new Error(`HTTP ${lr.status}/${mr.status}`);
        const l = (await lr.json()) as LayoutJson;
        const m = (await mr.json()) as MetricsJson;
        if (!alive) return;
        setLayout(l);
        setMetrics(m);
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : String(e));
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => { alive = false; };
  }, []);

  return { layout, metrics, error, loading };
}

export const TYPE_SHORT: Record<number, string> = {
  1: "Колба-резервуар",
  2: "Стол",
  3: "Клеть",
  4: "Колонна",
  5: "Ящик",
  6: "Штатив с бутылями",
  7: "Цепи",
  8: "Тренога с огнём",
  9: "Камень со мхом",
  10: "Кадка/бочка",
  11: "Лампа",
  12: "Механизм",
};
