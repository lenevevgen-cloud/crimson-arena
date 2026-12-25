const paths = {
  download: 'M8 1h4v8h4v2h-2v2h-2v2H8v-2H6v-2H4V9h4zM1 13h3v3h12v-3h3v6H1z',
  gallery: 'M1 1h8v8H1zm10 0h8v8h-8zM1 11h8v8H1zm10 0h8v8h-8z',
  cards: 'M1 1h13v2H3v11H1zM6 5h13v14H6zm2 2v10h9V7zm3 2h3v2h2v2h-2v2h-3v-2H9v-2h2z',
  sheets: 'M2 2h16v2h2v12h-2v2H2v-2H0V4h2zm0 2v9h2v-2h2V9h2V7h2v2h2v2h2v2h2v2h2V4zm0 12h12v-1h-2v-2h-2v-2H8v2H6v2H4v1zM13 6h3v3h-3z',
  upgrades: 'M8 1h4v2h3v2h3v5h-3V8h-3V6H8v2H5v2H2V5h3V3h3zM8 10h4v2h3v2h3v5h-3v-2h-3v-2H8v2H5v2H2v-5h3v-2h3z',
  skills: 'M7 0h6v6h-2v3h6v5h2v6h-6v-6h2v-3H5v3h2v6H1v-6h2V9h6V6H7z',
  shop: 'M6 1h8v2h2v3h2v2h2v10h-2v2H2v-2H0V8h2V6h2V3h2zm0 2v3h8V3zm-4 5v9h16V8h-2v4h-2V8H6v4H4V8z',
  search: 'M5 1h7v2h2v2h2v7h-2v2h-2v2H5v-2H3v-2H1V5h2V3h2zm0 2v2H3v7h2v2h7v-2h2V5h-2V3zm9 11h3v2h2v3h-3v-2h-2z',
  grid: 'M1 1h5v5H1zm7 0h5v5H8zm7 0h5v5h-5zM1 8h5v5H1zm7 0h5v5H8zm7 0h5v5h-5zM1 15h5v5H1zm7 0h5v5H8zm7 0h5v5h-5z',
  list: 'M1 2h4v4H1zm6 0h12v4H7zM1 8h4v4H1zm6 0h12v4H7zM1 14h4v4H1zm6 0h12v4H7z',
  close: 'M2 2h3v2h2v2h2v2h2V6h2V4h2V2h3v3h-2v2h-2v2h-2v2h2v2h2v2h2v3h-3v-2h-2v-2h-2v-2H9v2H7v2H5v2H2v-3h2v-2h2v-2h2V9H6V7H4V5H2z',
  down: 'M2 6h3v2h3v2h4V8h3V6h3v4h-3v2h-3v2H8v-2H5v-2H2z',
  arrow: 'M9 2h3v3h-2v2H8v2H6v2h2v2h2v2h2v3H9v-2H7v-2H5v-2H3V8h2V6h2V4h2z',
  expand: 'M1 1h7v2H3v5H1zm11 0h7v7h-2V3h-5zM1 12h2v5h5v2H1zm16 0h2v7h-7v-2h5z',
  copy: 'M1 1h13v3H3v10H1zM6 6h13v13H6zm2 2v9h9V8z',
  check: 'M1 9h3v2h2v2h2v-2h2V9h2V7h2V5h2V3h3v4h-2v2h-2v2h-2v2h-2v2H9v2H5v-2H3v-2H1z',
  zoom: 'M5 1h7v2h2v2h2v7h-2v2h-2v2H5v-2H3v-2H1V5h2V3h2zm0 2v2H3v7h2v2h7v-2h2V5h-2V3zm9 11h3v2h2v3h-3v-2h-2zM7 5h2v2h3v2H9v3H7V9H5V7h2z',
}

export type GlyphName = keyof typeof paths

export function Glyph({ name, size = 20, className = '' }: { name: GlyphName; size?: number; className?: string }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20" width={size} height={size} fill="currentColor" className={className}>
      <path fillRule="evenodd" d={paths[name]} />
    </svg>
  )
}