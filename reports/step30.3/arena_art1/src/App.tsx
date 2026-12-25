import { useEffect, useState } from 'react'
import { Controls, Gallery } from './Gallery'
import { Glyph } from './Glyph'
import { Concepts, Sheets } from './Showcase'

const views = [
  { id: 'icons', label: 'Иконки', glyph: 'gallery' },
  { id: 'cards', label: 'Карточки', glyph: 'cards' },
  { id: 'sheets', label: 'Листы превью', glyph: 'sheets' },
] as const

function currentView() {
  return views.find(view => location.hash === `#${view.id}`)?.id ?? 'icons'
}

function Banner() {
  return (
    <header className="banner">
      <picture aria-hidden="true">
        <source media="(max-width: 600px)" srcSet="/ui/horizon-small.png" />
        <img className="horizon" src="/ui/horizon.png" alt="" fetchPriority="high" />
      </picture>
      <div className="stars" aria-hidden="true"><i /><i /><i /><i /><i /></div>
      <div className="wrap banner-content">
        <h1><img src="/ui/wordmark.png" alt="AI_ART3_ICONS" width="792" height="80" /></h1>
        <p>56 иконок и 3 концепта карточек улучшений</p>
        <a className="download-pack" href="/AI_ART3_ICONS.zip" download="AI_ART3_ICONS.zip">
          <Glyph name="download" size={21} />
          Скачать всё
          <span>ZIP</span>
        </a>
      </div>
    </header>
  )
}

export default function App() {
  const [active, setActive] = useState(currentView)
  const [query, setQuery] = useState('')
  const [showList, setList] = useState(false)

  useEffect(() => {
    function handleHash() {
      setActive(currentView())
      const bannerHeight = document.querySelector('header')?.offsetHeight || 0
      if (window.scrollY > bannerHeight) window.scrollTo(0, bannerHeight)
    }
    window.addEventListener('hashchange', handleHash)
    return () => window.removeEventListener('hashchange', handleHash)
  }, [])

  return (
    <div className="app min-h-screen">
      <Banner />
      <div className="toolbar">
        <div className="wrap toolbar-inner">
          <nav className="flex items-stretch" aria-label="Разделы набора">
            {views.map(view => (
              <a
                key={view.id}
                className="nav-item flex items-center"
                aria-current={active === view.id ? 'page' : undefined}
                href={`#${view.id}`}
              >
                <Glyph name={view.glyph} size={19} />
                {view.label}
              </a>
            ))}
          </nav>
          {active === 'icons' ? (
            <Controls query={query} setQuery={setQuery} showList={showList} setList={setList} />
          ) : (
            <div className="toolbar-info">
              {active === 'cards' ? '1280 × 720' : '2 листа'} <b>/</b> PNG
            </div>
          )}
        </div>
      </div>
      <main className="wrap">
        <div key={active} className="page-content">
          {active === 'icons' && <Gallery query={query} setQuery={setQuery} showList={showList} />}
          {active === 'cards' && <Concepts />}
          {active === 'sheets' && <Sheets />}
        </div>
      </main>
    </div>
  )
}