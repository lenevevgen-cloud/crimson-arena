import { THEMES } from '../data/project';
import { makeScene, makeTile, makeCatalog, makeSilhouettes, fileName, type Raster } from './engine';

export interface ArtAsset {
  path: string;
  label: string;
  kind: 'scene' | 'tile' | 'catalog' | 'silhouette';
  themeId?: string;
  variant?: number;
  make: () => Raster;
}

export function projectAssets(): ArtAsset[] {
  const assets: ArtAsset[] = [];
  for (const theme of THEMES) {
    assets.push({ path: `scenes/${fileName(theme)}.png`, label: `${theme.name} · эскиз сцены`, kind: 'scene', themeId: theme.id, make: () => makeScene(theme, true) });
  }
  for (const theme of THEMES) {
    theme.variants.forEach((variant, index) => assets.push({
      path: `tiles/${fileName(theme)}-${variant.code.toLowerCase()}.png`,
      label: `${theme.name} · ${variant.name}`, kind: 'tile', themeId: theme.id, variant: index,
      make: () => makeTile(theme, index),
    }));
  }
  assets.push({ path: 'objects/all-objects.png', label: 'Все 40 объектов: крупно, мелко и силуэт', kind: 'catalog', make: makeCatalog });
  assets.push({ path: 'objects/silhouettes.png', label: '40 силуэтов одной заливкой', kind: 'silhouette', make: makeSilhouettes });
  return assets;
}

export function assetFileName(themeId: string): string {
  const theme = THEMES.find(t => t.id === themeId);
  return theme ? fileName(theme) : themeId;
}
