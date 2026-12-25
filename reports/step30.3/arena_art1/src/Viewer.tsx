import { useLayoutEffect, useRef, useState, type MouseEvent, type PropsWithChildren } from 'react'
import { Glyph } from './Glyph'

export const png = (uid: string) => `/AI_ART3_ICONS/${uid}.png`

export function Download({ uid, source = png(uid), compact = false }: {
  uid: string
  source?: string
  compact?: boolean
}) {
  return (
    <a
      className={compact ? 'icon-button' : 'outline-button'}
      href={source}
      download={`${uid}.png`}
      aria-label={`Скачать ${uid}.png`}
      title={`Скачать ${uid}.png`}
    >
      <Glyph name="download" size={17} />
      {!compact && 'Скачать PNG'}
    </a>
  )
}

export function Dialog({ className, onDismiss, children }: PropsWithChildren<{
  className: string
  onDismiss: () => void
}>) {
  const ref = useRef<HTMLDialogElement>(null)

  useLayoutEffect(() => {
    const element = ref.current!
    element.showModal()
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      element.close()
      document.body.style.overflow = previous
    }
  }, [])

  return (
    <dialog
      ref={ref}
      className={className}
      aria-labelledby="viewer-title"
      onCancel={onDismiss}
      onClick={(event) => {
        if (event.target === ref.current) onDismiss()
      }}
    >
      <div className="viewer-body">
        <button className="icon-button viewer-close" onClick={onDismiss} aria-label="Закрыть" title="Закрыть (Esc)">
          <Glyph name="close" size={19} />
        </button>
        {children}
      </div>
    </dialog>
  )
}

export type FocusPoint = { x: number; y: number }

export function MediaViewer({ uid, source = png(uid), name, initialFocus, onDismiss }: {
  uid: string
  source?: string
  name: string
  initialFocus?: FocusPoint
  onDismiss: () => void
}) {
  const [fullSize, setFullSize] = useState(Boolean(initialFocus))
  const stage = useRef<HTMLDivElement>(null)
  const image = useRef<HTMLImageElement>(null)
  const target = useRef(initialFocus ?? { x: 0.5, y: 0.5 })
  const drag = useRef({ x: 0, y: 0, active: false, moved: false })

  function toggleSize(e: MouseEvent<HTMLButtonElement>) {
    const img = image.current
    if (!img) return
    const onImage = e.detail && e.currentTarget.contains(img)
    if (onImage && drag.current.moved) return
    const bounds = img.getBoundingClientRect()
    // Preserve the selected part of the picture even if it is letterboxed.
    const scale = Math.min(bounds.width / img.naturalWidth, bounds.height / img.naturalHeight)
    target.current = {
      x: .5 + (onImage ? (e.clientX - bounds.left - bounds.width / 2) / (img.naturalWidth * scale) : 0),
      y: .5 + (onImage ? (e.clientY - bounds.top - bounds.height / 2) / (img.naturalHeight * scale) : 0),
    }
    setFullSize(!fullSize)
  }

  function center() {
    const el = stage.current
    const img = image.current
    if (!fullSize || !el || !img) return
    el.scrollTo(target.current.x * img.naturalWidth - el.clientWidth / 2, target.current.y * img.naturalHeight - el.clientHeight / 2)
  }

  useLayoutEffect(center, [fullSize])

  return (
    <Dialog className="media-viewer" onDismiss={onDismiss}>
      <div className="media-toolbar flex items-center gap-3">
        <h2 className="mr-auto" id="viewer-title">{name}</h2>
        <button className="outline-button" onClick={toggleSize} aria-pressed={fullSize} title="Изменить масштаб">
          <Glyph name={fullSize ? 'expand' : 'zoom'} size={17} />
          {fullSize ? 'Вписать' : '1:1'}
        </button>
        <Download compact uid={uid} source={source} />
      </div>
      <div ref={stage} className={`image-stage ${fullSize ? 'unscaled' : ''}`}>
        <button
          onClick={toggleSize}
          onPointerDown={e => {
            const active = fullSize && e.pointerType === 'mouse'
            if (active) e.currentTarget.setPointerCapture(e.pointerId)
            drag.current = { x: e.clientX, y: e.clientY, active, moved: false }
          }}
          onPointerMove={e => {
            const point = drag.current
            if (!point.active) return
            const dx = point.x - e.clientX
            const dy = point.y - e.clientY
            if (!point.moved && Math.abs(dx) + Math.abs(dy) < 4) return
            stage.current?.scrollBy(dx, dy)
            drag.current = { x: e.clientX, y: e.clientY, active: true, moved: true }
          }}
          onLostPointerCapture={() => { drag.current.active = false }}
          aria-label={fullSize ? 'Вписать в экран' : 'Открыть в масштабе 1:1'}
        >
          <img src={source} alt={name} ref={image} onLoad={center} draggable={false} />
        </button>
      </div>
    </Dialog>
  )
}