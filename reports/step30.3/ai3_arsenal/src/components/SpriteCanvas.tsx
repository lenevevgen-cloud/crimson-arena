import { useEffect, useMemo, useRef } from 'react';
import { PixelGrid } from '../art/engine';
import { renderCharacter, ClassId } from '../art/characters';
import { gridToCanvas } from '../utils/export';

const cache = new Map<string, PixelGrid>();
export function getCachedGrid(classId: ClassId, premium: boolean, portrait: boolean): PixelGrid {
  const key = `${classId}:${premium ? 1 : 0}:${portrait ? 1 : 0}`;
  let g = cache.get(key);
  if (!g) {
    g = renderCharacter(classId, { premium, portrait });
    cache.set(key, g);
  }
  return g;
}

export type BgMode = 'floor' | 'alpha' | 'slate' | 'light';
export const FLOOR_HEX = '#141018';

interface Props {
  classId: ClassId;
  premium?: boolean;
  portrait?: boolean;
  size?: number; // CSS width & height in px (square)
  bgMode?: BgMode;
  silhouette?: boolean;
  silhouetteHex?: string;
  silhouetteBg?: string;
  glow?: boolean;
  nativeThirty?: boolean; // render true 30x30 nearest-neighbor downsampled buffer, displayed at size
  className?: string;
  style?: React.CSSProperties;
}

export function SpriteCanvas({
  classId,
  premium = false,
  portrait = false,
  size = 256,
  bgMode = 'floor',
  silhouette = false,
  silhouetteHex = '#9fd8f0',
  silhouetteBg,
  glow = false,
  nativeThirty = false,
  className = '',
  style,
}: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const grid = useMemo(() => getCachedGrid(classId, premium, portrait), [classId, premium, portrait]);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, c.width, c.height);

    const src = gridToCanvas(grid);
    if (nativeThirty) {
      c.width = 30;
      c.height = 30;
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(src, 0, 0, 30, 30);
    } else {
      if (c.width !== grid.W || c.height !== grid.H) {
        c.width = grid.W;
        c.height = grid.H;
      }
      ctx.clearRect(0, 0, c.width, c.height);
      if (silhouette) {
        // Draw solid silhouette mask from index data (preserves exact alpha contour)
        const img = ctx.createImageData(grid.W, grid.H);
        for (let i = 0; i < grid.W * grid.H; i++) {
          if (grid.buf[i]) {
            img.data[i * 4 + 3] = 255;
          }
        }
        const tmp = document.createElement('canvas');
        tmp.width = grid.W;
        tmp.height = grid.H;
        tmp.getContext('2d')!.putImageData(img, 0, 0);
        ctx.drawImage(tmp, 0, 0);
        ctx.globalCompositeOperation = 'source-in';
        ctx.fillStyle = silhouetteHex;
        ctx.fillRect(0, 0, grid.W, grid.H);
        ctx.globalCompositeOperation = 'source-over';
      } else {
        ctx.drawImage(src, 0, 0);
      }
    }
  }, [grid, silhouette, silhouetteHex, nativeThirty]);

  const bgStyle: React.CSSProperties = {};
  const bgClass = (() => {
    if (silhouette && silhouetteBg) return '';
    if (bgMode === 'alpha') return 'sprite-alpha-checker';
    if (bgMode === 'slate') return '';
    if (bgMode === 'light') return '';
    return '';
  })();

  if (silhouette && silhouetteBg) bgStyle.backgroundColor = silhouetteBg;
  else if (bgMode === 'floor') bgStyle.backgroundColor = FLOOR_HEX;
  else if (bgMode === 'slate') bgStyle.backgroundColor = '#2a2432';
  else if (bgMode === 'light') bgStyle.backgroundColor = '#6b7fb0';

  return (
    <canvas
      ref={ref}
      className={`pixelated block select-none ${bgClass} ${className}`}
      style={{
        width: size,
        height: size,
        ...bgStyle,
        filter: glow && !silhouette ? 'drop-shadow(0 0 6px rgba(159,216,240,0.45)) drop-shadow(0 0 14px rgba(159,216,240,0.2))' : undefined,
        ...style,
      }}
    />
  );
}
