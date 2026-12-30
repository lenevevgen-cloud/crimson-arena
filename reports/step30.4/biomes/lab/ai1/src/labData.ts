import { useCallback, useEffect, useMemo, useRef, useState } from "react";

export type Placement = {
  id: string;
  sprite: string;
  file: string;
  kind: string;
  variant: string;
  cluster: string;
  zone: string;
  x: number;
  y: number;
  w: number;
  h: number;
  cx: number;
  baseY: number;
  radius: number;
};

export type LayoutJson = {
  generated: string;
  canvas: { width: number; height: number; aspect: string };
  heroPx: number;
  substrate: {
    file: string;
    sourceSize: number[];
    substrateSize: number[];
    upscale: number;
    crop: { x: number; y: number; note: string };
  };
  wallBandPx: { left: number; right: number; top: number; bottom: number };
  fieldInterior: { x0: number; y0: number; x1: number; y1: number };
  centerZone: {
    shape: string;
    cx: number;
    cy: number;
    a: number;
    b: number;
    areaShareOfArena: number;
    rule: string;
  };
  kinds: { kind: string; label: string; variants: { id: string; w: number; h: number }[] }[];
  clusters: { id: string; zone: string; cx: number; cy: number; members: string[] }[];
  sprites: {
    id: string;
    kind: string;
    variant: string;
    file: string;
    silhouette: string;
    kindLabel: string;
    w: number;
    h: number;
    targetHeightPx: number;
    opaqueArea: number;
    alphaHaloPct: number;
    keyResiduePct: number;
  }[];
  violations: string[];
};

export type MetricsJson = {
  generated: string;
  canvas: { width: number; height: number; pixels: number; format: string };
  checks: {
    arenaIsExactly1280x720: boolean;
    spriteCount: number;
    expectedSprites: number;
    placements: number;
    spritesInsideField: boolean;
    bboxIntersections: number;
    alphaIntersections: number;
    spritesOnWall: number;
  };
  centerFill: {
    zoneShape: string;
    zoneAreaPx: number;
    zoneAreaSharePct: number;
    blockedPxInZone: number;
    fillPct: number;
    glowPxInZone: number;
    glowPctInZone: number;
    rule: string;
  };
  orangeShare: {
    pixels: number;
    pct: number;
    budgetPct: number;
    pass: boolean;
    definition: string;
  };
  greenShare: { pixels: number; pct: number };
  toneSpread: {
    meanLum: number;
    stdLum: number;
    p05: number;
    p50: number;
    p95: number;
    rangeP05toP95: number;
    bins32: number[];
    floorMean: number[];
  };
  wallBandPx: { left: number; right: number; top: number; bottom: number };
  collision: { mask: string; blockedPct: number };
  scale: {
    heroPx: number;
    spriteHeightsPx: number[];
    spriteHeightRatioToHero: number[];
    minRatio: number;
    maxRatio: number;
  };
  storage: Record<string, string>;
};

export const ARENA_W = 1280;
export const ARENA_H = 720;

import { BUNDLED_JSON, BUNDLED_URLS } from "./generated/assets";

const BASE = "/";

function keyOf(p: string) {
  const k = p.replace(/^(\/|\.\/)+/, "");
  return k.startsWith("lab/") ? k : `lab/${k}`;
}

/**
 * Resolves a lab artifact. Every artifact is shipped inside the bundle as a
 * data URI, so the page renders from the files themselves and the download
 * buttons hand back exactly the stored bytes.
 */
export function assetUrl(p: string) {
  const k = keyOf(p);
  return BUNDLED_URLS[k] ?? `${BASE.replace(/\/$/, "")}${k}`;
}

/** True when the artifact is embedded in the bundle (no network needed). */
export function isBundled(p: string) {
  return Boolean(BUNDLED_URLS[keyOf(p)]);
}

/** Fetch a binary asset and hand back an object URL for <img> / download. */
/** Returns a usable URL for the artifact, embedded or remote. */
export function useAssetUrl(path: string | null) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!path) {
      setUrl(null);
      return;
    }
    const embedded = assetUrl(path);
    if (isBundled(path)) {
      setUrl(embedded);
      return;
    }
    let revoke: string | null = null;
    let alive = true;
    fetch(embedded)
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`${r.status}`))))
      .then((b) => {
        if (!alive) return;
        revoke = URL.createObjectURL(b);
        setUrl(revoke);
      })
      .catch(() => alive && setUrl(embedded));
    return () => {
      alive = false;
      if (revoke) URL.revokeObjectURL(revoke);
    };
  }, [path]);
  return url;
}

export function useJson<T>(path: string) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const embedded = BUNDLED_JSON[keyOf(path)];
    if (embedded) {
      setData(embedded as T);
      return;
    }
    let alive = true;
    fetch(assetUrl(path))
      .then((r) => {
        if (!r.ok) throw new Error(`${r.status}`);
        return r.json();
      })
      .then((j) => alive && setData(j))
      .catch((e) => alive && setError(String(e)));
    return () => {
      alive = false;
    };
  }, [path]);
  return { data, error };
}

/**
 * Saves a file exactly as it is stored: PNGs stay byte-for-byte PNG,
 * JSONs stay JSON, the zip stays a zip.
 */
export function useDownloader() {
  const [busy, setBusy] = useState<string | null>(null);
  const download = useCallback(async (path: string, filename?: string) => {
    setBusy(path);
    try {
      const k = keyOf(path);
      const url = assetUrl(path);
      let blob: Blob;
      if (BUNDLED_URLS[k]) {
        blob = await (await fetch(url)).blob();
      } else if (BUNDLED_JSON[k]) {
        blob = new Blob([JSON.stringify(BUNDLED_JSON[k], null, 2)], {
          type: "application/json",
        });
      } else {
        const res = await fetch(url);
        blob = await res.blob();
      }
      const name = filename ?? path.split("/").pop() ?? "file";
      const objUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = objUrl;
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(objUrl), 4000);
    } finally {
      setBusy(null);
    }
  }, []);
  return { download, busy };
}

/** Reads mask.png alpha into a Uint8Array so the hero can be collision-tested. */
export function useCollisionMask(enabled: boolean) {
  const maskRef = useRef<Uint8Array | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.src = assetUrl("mask.png");
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = img.naturalWidth;
      c.height = img.naturalHeight;
      const ctx = c.getContext("2d");
      if (!ctx) return;
      ctx.drawImage(img, 0, 0);
      const d = ctx.getImageData(0, 0, c.width, c.height).data;
      const m = new Uint8Array(c.width * c.height);
      for (let i = 0; i < m.length; i++) m[i] = d[i * 4 + 3] > 8 ? 1 : 0;
      if (!alive) return;
      maskRef.current = m;
      setReady(true);
    };
    return () => {
      alive = false;
    };
  }, [enabled]);
  const test = useCallback(
    (cx: number, cy: number, r: number) => {
      const m = maskRef.current;
      if (!m) return false;
      const W = ARENA_W;
      const H = ARENA_H;
      for (let a = 0; a < 12; a++) {
        const ang = (a / 12) * Math.PI * 2;
        const x = Math.round(cx + Math.cos(ang) * r);
        const y = Math.round(cy + Math.sin(ang) * r);
        if (x < 0 || y < 0 || x >= W || y >= H) return true;
        if (m[y * W + x]) return true;
      }
      const xi = Math.round(cx);
      const yi = Math.round(cy);
      if (xi < 0 || yi < 0 || xi >= W || yi >= H) return true;
      return m[yi * W + xi] === 1;
    },
    []
  );
  return { test, ready };
}

export function useHeroDrag(initial: { x: number; y: number }) {
  const [pos, setPos] = useState(initial);
  const dragging = useRef(false);
  const onPointerDown = useCallback((e: React.PointerEvent) => {
    (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
    dragging.current = true;
  }, []);
  const onPointerMove = useCallback((e: React.PointerEvent, scale: number, bounds: DOMRect | null) => {
    if (!dragging.current || !bounds) return;
    const x = (e.clientX - bounds.left) / scale;
    const y = (e.clientY - bounds.top) / scale;
    setPos({ x, y });
  }, []);
  const onPointerUp = useCallback(() => {
    dragging.current = false;
  }, []);
  return { pos, setPos, dragging, handlers: { onPointerDown, onPointerMove, onPointerUp } };
}

export const ZONE_COLORS: Record<string, string> = {
  "wall-top": "#c9a227",
  "wall-right": "#c9a227",
  "wall-bottom": "#c9a227",
  "wall-left": "#c9a227",
  mid: "#7fb2a3",
};

export function useScaleToFit(containerW: number, containerH: number) {
  return useMemo(() => {
    if (!containerW || !containerH) return 1;
    return Math.min(containerW / ARENA_W, containerH / ARENA_H);
  }, [containerW, containerH]);
}
