import { useEffect, useRef, useMemo } from 'react';
import type { Theme, DecorObject } from '../data/project';
import { makeScene, makeTile, makeObject, type Raster } from '../art/engine';

export function PixelCanvas({ image, className = '', label }: { image: Raster; className?: string; label: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    canvas.width = image.width; canvas.height = image.height;
    const ctx = canvas.getContext('2d');
    ctx?.putImageData(new ImageData(new Uint8ClampedArray(image.data), image.width, image.height), 0, 0);
  }, [image]);
  return <canvas ref={ref} className={`pixel-canvas ${className}`} role="img" aria-label={label} />;
}

export function SceneCanvas({ theme, zones = true, className = '', variant = 0 }: { theme: Theme; zones?: boolean; className?: string; variant?: number }) {
  const image = useMemo(() => makeScene(theme, zones, variant), [theme, zones, variant]);
  return <PixelCanvas image={image} className={className} label={`Пиксельный эскиз сверху: ${theme.name}, уровень ${theme.level}`} />;
}

export function TileCanvas({ theme, variant = 0, className = '' }: { theme: Theme; variant?: number; className?: string }) {
  const image = useMemo(() => makeTile(theme, variant), [theme, variant]);
  return <PixelCanvas image={image} className={className} label={`Образец пола: ${theme.name}, вариант ${theme.variants[variant].code}`} />;
}

export function ObjectCanvas({ theme, object, silhouette = false, className = '' }: { theme: Theme; object: DecorObject; silhouette?: boolean; className?: string }) {
  const image = useMemo(() => makeObject(theme, object, silhouette, 4), [theme, object, silhouette]);
  return <PixelCanvas image={image} className={className} label={`${object.name}${silhouette ? ', силуэт одной заливкой' : ''}`} />;
}
