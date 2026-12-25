import { useEffect, useState } from 'react'
import { Glyph } from './Glyph'
import { Download, MediaViewer, png, type FocusPoint } from './Viewer'

const concepts = ['Тесла-пластина', 'Шеврон-слэб', 'Кристалл-осколок']
const upgrades = ['Трофейщик', 'Бронебойность', 'Смертельный взгляд']

export function Concepts() {
  const [concept, setConcept] = useState(1)
  const [selected, setSelected] = useState(1)
  const [expanded, setExpanded] = useState(false)
  const uid = `cards_concept${concept}`
  const frames = [`/ui/hover${concept}-0.png`, png(uid), `/ui/hover${concept}-2.png`]
  const source = frames[selected]

  useEffect(() => {
    function selectWithKeys(event: KeyboardEvent) {
      if (event.metaKey || event.altKey || event.ctrlKey) return
      if (['1', '2', '3'].includes(event.key)) setSelected(Number(event.key) - 1)
    }
    window.addEventListener('keydown', selectWithKeys)
    return () => window.removeEventListener('keydown', selectWithKeys)
  }, [])

  return (
    <section className="concepts" aria-label="Концепты карточек">
      <div className="concept-header">
        <div className="concept-switch" role="group" aria-label="Концепт оформления">
          {concepts.map((name, i) => (
            <button key={name} aria-pressed={i+1 === concept} onClick={() => { setConcept(i+1); setSelected(1) }}>
              <span>0{i+1}</span> {name}
            </button>
          ))}
        </div>
        <code className="concept-file">{uid}.png</code>
        <div className="concept-tools flex items-center gap-3">
          <button className="icon-button" onClick={() => setExpanded(true)} title="Увеличить" aria-label="Увеличить концепт">
            <Glyph name="expand" />
          </button>
          <Download uid={uid} source={source} />
        </div>
      </div>
      <div className={`concept-preview concept-${concept}`} key={uid}>
        {frames.map((src, i) => (
          <img key={src} src={src} alt={i === selected ? `${concepts[concept-1]}: ${upgrades[i]}` : ''}
            width="1280" height="720" className={i === selected ? 'active-frame' : ''} />
        ))}
        <div className="choices" role="group" aria-label="Выделение карточки">
          {upgrades.map((title, i) => (
            <button key={title} aria-label={title} aria-pressed={selected === i}
              onMouseEnter={() => setSelected(i)} onFocus={() => setSelected(i)} onClick={() => setSelected(i)} />
          ))}
        </div>
      </div>
      <p className="preview-hint">Нажмите на карточку или используйте клавиши 1, 2, 3. PNG сохранится с текущим выделением.</p>
      {expanded && (
        <MediaViewer
          name={concepts[concept-1]}
          uid={uid}
          source={source}
          initialFocus={window.innerWidth < 900 ? { x: [.22, .5, .78][selected], y: .5 } : undefined}
          onDismiss={() => setExpanded(false)}
        />
      )}
    </section>
  )
}

const sheets = [
  { name: 'Все иконки', uid: 'icons_new', width: 2384, height: 2632 },
  { name: 'Крупный план', uid: 'icons_zoom', width: 2520, height: 1440 },
]

export function Sheets() {
  const [active, setActive] = useState<{ uid: string; name: string; initialFocus: FocusPoint } | null>(null)
  return (
    <div className="sheets grid gap-10 md:grid-cols-2">
      {sheets.map(sheet => (
        <section key={sheet.uid}>
          <div className="sheet-header flex items-center justify-between gap-3">
            <div>
              <h2>{sheet.name}</h2>
              <code>{sheet.uid}.png</code>
            </div>
            <Download uid={sheet.uid} />
          </div>
          <button
            className="sheet-preview"
            onClick={event => {
              const rect = event.currentTarget.getBoundingClientRect()
              setActive({ ...sheet, initialFocus: {
                x: event.detail ? (event.clientX - rect.left) / rect.width : 0,
                y: event.detail ? (event.clientY - rect.top) / rect.height : 0,
              } })
            }}
            aria-label={`Увеличить лист: ${sheet.name}`}
          >
            <img src={png(sheet.uid)} alt={sheet.name} width={sheet.width} height={sheet.height} />
            <span><Glyph name="expand" /></span>
          </button>
        </section>
      ))}
      {active && <MediaViewer {...active} onDismiss={() => setActive(null)} />}
    </div>
  )
}