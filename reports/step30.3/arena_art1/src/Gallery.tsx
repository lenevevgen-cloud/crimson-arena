import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import groups from './catalog.json'
import { Glyph, type GlyphName } from './Glyph'
import { Dialog, Download, png } from './Viewer'

type Sprite = (typeof groups)[number]['items'][number]
type Controls = {
  query: string
  showList: boolean
  setQuery: (query: string) => void
  setList: (list: boolean) => void
}

const normalize = (input: string) => input.toLowerCase().replace(/ё/g, 'е').replace(/[_\s-]+/g, ' ').trim()

export function Controls({ query, showList, setQuery, setList }: Controls) {
  const search = useRef<HTMLInputElement>(null)

  function updateSearch(value: string) {
    const top = document.querySelector('header')?.offsetHeight ?? 0
    if (window.scrollY > top) window.scrollTo(0, top)
    setQuery(value)
  }

  useEffect(() => {
    const focusSearch = (event: KeyboardEvent) => {
      if (event.key !== '/' || event.ctrlKey || event.altKey || event.metaKey) return
      if (document.activeElement === search.current || document.querySelector('dialog[open]')) return
      event.preventDefault()
      search.current?.focus()
    }
    window.addEventListener('keydown', focusSearch)
    return () => window.removeEventListener('keydown', focusSearch)
  }, [])

  return (
    <div className="gallery-controls flex items-center">
      <div className="search flex items-center gap-3" role="search">
        <label htmlFor="search-sprites"><Glyph name="search" size={18} /></label>
        <input
          ref={search}
          id="search-sprites"
          type="text"
          aria-label="Поиск по имени или UID"
          placeholder="Поиск по имени или UID"
          autoComplete="off"
          spellCheck={false}
          value={query}
          onChange={(e) => updateSearch(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') {
              if (query) updateSearch('')
              else e.currentTarget.blur()
            }
          }}
        />
        {query ? (
          <button className="clear-search" aria-label="Очистить поиск" onClick={() => { updateSearch(''); search.current?.focus() }}>
            <Glyph name="close" size={16} />
          </button>
        ) : <kbd>/</kbd>}
      </div>
      <div className="view-toggle flex items-center" role="group" aria-label="Вид каталога">
        <button title="Сетка" aria-label="Сетка" aria-pressed={!showList} onClick={() => setList(false)}>
          <Glyph name="grid" size={17} />
        </button>
        <button title="Список, иконки 40 px" aria-label="Список, иконки 40 px" aria-pressed={showList} onClick={() => setList(true)}>
          <Glyph name="list" size={19} />
        </button>
      </div>
    </div>
  )
}

function CopyUid({ uid }: { uid: string }) {
  const [copied, setCopied] = useState(false)
  const text = useRef<HTMLElement>(null)
  useEffect(() => {
    if (!copied) return
    const id = window.setTimeout(() => setCopied(false), 1600)
    return () => window.clearTimeout(id)
  }, [copied])

  async function copy() {
    try {
      await navigator.clipboard.writeText(uid)
      setCopied(true)
    } catch {
      if (!text.current) return
      const range = document.createRange()
      range.selectNodeContents(text.current)
      const selection = window.getSelection()
      selection?.removeAllRanges()
      selection?.addRange(range)
      setCopied(document.execCommand('copy'))
    }
  }

  return (
    <button className="copy-uid inline-flex items-center gap-2" onClick={copy} title="Скопировать UID" aria-label={`Скопировать UID ${uid}`}>
      <code ref={text}>{uid}</code>
      <Glyph name={copied ? 'check' : 'copy'} size={15} />
      <span role="status" className="sr-only">{copied ? 'UID скопирован' : ''}</span>
    </button>
  )
}

function SpriteViewer({ items, initial, onDismiss }: { items: Sprite[]; initial: number; onDismiss: () => void }) {
  const [index, setIndex] = useState(initial)
  const [size, setSize] = useState(256)
  const stage = useRef<HTMLDivElement>(null)
  const { uid, name } = items[index]
  const move = useCallback((by: number) => {
    setIndex(i => (i + by + items.length) % items.length)
  }, [items.length])

  useLayoutEffect(() => {
    const el = stage.current
    if (el) el.scrollTo((el.scrollWidth - el.clientWidth) / 2, (el.scrollHeight - el.clientHeight) / 2)
  }, [uid, size])

  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      if (e.key === 'ArrowLeft') move(-1)
      if (e.key === 'ArrowRight') move(1)
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [move])

  return (
    <Dialog className="sprite-viewer" onDismiss={onDismiss}>
      <div className="viewer-heading">
        <div aria-live="polite">
          <h2 id="viewer-title">{name}</h2>
          <CopyUid key={uid} uid={uid} />
        </div>
        {items.length > 1 && (
          <div className="viewer-paging flex items-center">
            <button className="icon-button" aria-label="Предыдущая иконка" onClick={() => move(-1)}>
              <Glyph name="arrow" size={18} />
            </button>
            <code>{index + 1} / {items.length}</code>
            <button className="icon-button" aria-label="Следующая иконка" onClick={() => move(1)}>
              <Glyph name="arrow" className="rotate-180" size={18} />
            </button>
          </div>
        )}
      </div>
      <div ref={stage} className={`sprite-stage ${size === 512 ? 'full-size' : ''}`} key={`${uid}-${size}`}>
        <img src={png(uid)} alt={name} width={size} height={size} draggable={false} />
      </div>
      <div className="sprite-sizes flex items-center justify-center" role="group" aria-label="Размер просмотра">
        {[40, 128, 256, 512].map(n => (
          <button key={n} aria-pressed={size === n} onClick={() => setSize(n)}>{n} px</button>
        ))}
      </div>
      <div className="viewer-footer flex items-center justify-between gap-2">
        <span>PNG <b>/</b> 512 &times; 512</span>
        <Download uid={uid} />
      </div>
    </Dialog>
  )
}

export function Gallery({ query, showList, setQuery }: Omit<Controls, 'setList'>) {
  const [closed, setClosed] = useState<string[]>([])
  const [viewing, setViewing] = useState<number | null>(null)
  const term = normalize(query)
  const filtered = groups.map(group => ({
    ...group,
    items: group.items.filter(icon => normalize(`${icon.name} ${icon.uid}`).includes(term)),
  })).filter(group => group.items.length)
  const results = filtered.flatMap(group => group.items)

  function toggle(id: string) {
    setClosed(ids => ids.includes(id) ? ids.filter(value => id !== value) : [...ids, id])
  }

  useEffect(() => setClosed([]), [term])

  return (
    <div className="gallery">
      {filtered.map(group => {
        const open = !closed.includes(group.id)
        return (
          <section className="asset-group" key={group.id}>
            <h2>
              <button className="group-heading" aria-expanded={open} onClick={() => toggle(group.id)}>
                <Glyph className="category-mark" name={group.id as GlyphName} size={23} />
                {group.title}
                <span className="group-count">{group.items.length}</span>
                <span className="heading-rule" />
                <Glyph name="down" size={18} className="collapse-icon" />
              </button>
            </h2>
            {open && (
              <ul className={showList ? 'sprite-list' : 'sprite-grid'}>
                {group.items.map(icon => (
                  <li key={icon.uid}>
                    <button
                      className="sprite-button"
                      onClick={() => setViewing(results.indexOf(icon))}
                      aria-haspopup="dialog"
                      aria-label={`${icon.name}, ${icon.uid}`}
                    >
                      <img src={png(icon.uid)} alt="" width="96" height="96" draggable={false} />
                      <span className="sprite-label">
                        <span className="sprite-name" data-long={icon.name.length >= 18 || undefined}>{icon.name}</span>
                        <code>{icon.uid}</code>
                      </span>
                    </button>
                    {showList && <Download compact uid={icon.uid} />}
                  </li>
                ))}
              </ul>
            )}
          </section>
        )
      })}
      {!results.length && (
        <div className="empty-gallery flex flex-col items-center gap-4" role="status">
          <Glyph name="search" size={36} />
          <h2>Иконки не найдены</h2>
          <button onClick={() => setQuery('')} className="outline-button">Сбросить поиск</button>
        </div>
      )}
      {viewing !== null && (
        <SpriteViewer items={results} initial={viewing} onDismiss={() => setViewing(null)} />
      )}
    </div>
  )
}