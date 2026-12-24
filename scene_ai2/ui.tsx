import { useEffect, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { ArrowUpRight, Check, Copy, X, CircleCheck, LoaderCircle, Archive, FileText, ShieldCheck, FileJson, Download } from 'lucide-react';
import type { Theme, DecorObject } from '../data/project';
import { ObjectCanvas } from './PixelCanvas';

export function PixelLogo({ small = false }: { small?: boolean }) {
  return <span className={`pixel-logo ${small ? 'small' : ''}`} aria-hidden="true"><svg viewBox="0 0 32 32" width="34" height="34" shapeRendering="crispEdges"><path fill="#e2653f" d="M12 2h8v4h4v4h4v12h-4v4H8v-4H4V10h4V6h4z"/><path fill="#f2a25c" d="M12 6h4v4h4v4h4v8H8v-8h4z"/><path fill="#1c1f2e" d="M14 14h4v4h4v6H10v-6h4z"/><path fill="#e2653f" d="M14 20h4v4h-4z"/><path fill="#9fd8f0" d="M2 26h4v4H2zM26 2h4v4h-4z"/></svg></span>;
}

export function IconButton({ children, label, onClick, className = '', disabled = false }: { children: ReactNode; label: string; onClick?: () => void; className?: string; disabled?: boolean }) {
  return <button type="button" className={`icon-button ${className}`} aria-label={label} title={label} onClick={onClick} disabled={disabled}>{children}</button>;
}

export function Badge({ children, tone = 'neutral', dot = false, className = '' }: { children: ReactNode; tone?: 'neutral' | 'orange' | 'cyan' | 'gold'; dot?: boolean; className?: string }) {
  return <span className={`badge badge-${tone} ${className}`}>{dot && <i className="status-dot" />}{children}</span>;
}

export function Modal({ title, eyebrow, children, onClose, size = 'medium' }: { title: string; eyebrow?: string; children: ReactNode; onClose: () => void; size?: 'small' | 'medium' | 'large' }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    ref.current?.querySelector<HTMLElement>('button, input, [tabindex="0"]')?.focus();
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'Tab') {
        const items = ref.current?.querySelectorAll<HTMLElement>('button:not([disabled]), input, select, a[href], [tabindex="0"]');
        if (!items?.length) return;
        const first = items[0], last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener('keydown', key);
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', key); previous?.focus(); };
  }, [onClose]);
  return createPortal(<div className="modal-backdrop" onMouseDown={e => e.target === e.currentTarget && onClose()}><div ref={ref} className={`modal modal-${size}`} role="dialog" aria-modal="true" aria-label={title}><div className="modal-heading"><div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h2>{title}</h2></div><IconButton label="Закрыть окно" onClick={onClose}><X size={20} /></IconButton></div><div className="modal-body">{children}</div></div></div>, document.body);
}

export function ObjectCard({ theme, object, onSelect, compact = false, showTheme = false }: { theme: Theme; object: DecorObject; onSelect: () => void; compact?: boolean; showTheme?: boolean }) {
  return <button type="button" className={`object-card ${compact ? 'object-card-compact' : ''}`} onClick={onSelect}><div className="sprite-stage"><span className="sprite-scale">{compact ? '×3' : '×4'}</span><ObjectCanvas theme={theme} object={object} />{!compact && <Badge tone={object.role === 'Зона' ? 'orange' : 'neutral'}>{object.role}</Badge>}</div><div className="object-card-info"><div className="object-name-row"><h3>{object.name}</h3><ArrowUpRight size={15} /></div>{showTheme && <span className="object-theme-name">{String(theme.level).padStart(2, '0')} / {theme.name}</span>}<div className="object-card-meta">{compact && <span>{object.role}</span>}<span className="mono">{object.w} × {object.h} px</span></div></div></button>;
}

export function CopyButton({ value, onCopied, label = 'Скопировать' }: { value: string; onCopied?: () => void; label?: string }) {
  const [copied, setCopied] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  return <button type="button" className={`copy-button ${copied ? 'copied' : ''}`} title={label} aria-label={copied ? 'Скопировано' : label} onClick={async () => { try { await navigator.clipboard.writeText(value); setCopied(true); onCopied?.(); timer.current = setTimeout(() => setCopied(false), 1800); } catch { setCopied(false); } }}>{copied ? <Check size={13} /> : <Copy size={13} />}{copied ? <span>Скопировано</span> : <span>{label}</span>}</button>;
}

export function Toast({ message, onClose, busy }: { message: string; onClose: () => void; busy?: { percent: number; label: string } | null }) {
  return <div className={`toast ${busy ? 'toast-busy' : ''}`} role="status"><span className="toast-icon">{busy ? <LoaderCircle size={20} className="spin" /> : <CircleCheck size={20} />}</span><div><strong>{message}</strong>{busy && <><span>{busy.label}</span><div className="progress-track"><i style={{ width: `${busy.percent}%` }} /></div></>}</div>{!busy && <IconButton label="Закрыть уведомление" onClick={onClose}><X size={15} /></IconButton>}</div>;
}

export function DownloadMenu({ open, onClose, onBundle, onDocument, onAudit, onManifest, busy, compact = false }: { open: boolean; onClose: () => void; onBundle: () => void; onDocument: () => void; onAudit: () => void; onManifest: () => void; busy: boolean; compact?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const click = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node) && !(e.target as Element).closest('[data-download-trigger]')) onClose(); };
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('mousedown', click); document.addEventListener('keydown', key);
    return () => { document.removeEventListener('mousedown', click); document.removeEventListener('keydown', key); };
  }, [open, onClose]);
  if (!open) return null;
  return <div ref={ref} className={`download-menu ${compact ? 'download-menu-compact' : ''}`}><span className="menu-eyebrow">МАТЕРИАЛЫ ФАЗЫ 1</span><button className="download-menu-item primary-item" disabled={busy} onClick={onBundle}><span className="menu-item-icon"><Archive size={21} /></span><span><strong>{busy ? 'Собираем пакет…' : 'Полный пакет'}</strong><small>42 PNG + документ + аудит · ZIP</small></span><ArrowUpRight size={16} /></button><button className="download-menu-item" onClick={onDocument}><span className="menu-item-icon"><FileText size={20} /></span><span><strong>Документ фазы 1</strong><small>Концепция и каталог · Markdown</small></span></button><button className="download-menu-item" onClick={onAudit}><span className="menu-item-icon"><ShieldCheck size={20} /></span><span><strong>Цветовой аудит</strong><small>Счётчик каждого пикселя · CSV</small></span></button><button className="download-menu-item" onClick={onManifest}><span className="menu-item-icon"><FileJson size={20} /></span><span><strong>Манифест генерации</strong><small>Сиды и формулы · JSON</small></span></button><div className="download-menu-footer"><Download size={12} /><span>Без сглаживания. Без скрытых цветов.</span></div></div>;
}

export function EmptyState({ title, description, onReset }: { title: string; description: string; onReset?: () => void }) {
  return <div className="empty-state"><div className="empty-pixel-icon"><span /><span /><span /></div><h3>{title}</h3><p>{description}</p>{onReset && <button className="button button-secondary" onClick={onReset}>Сбросить фильтры</button>}</div>;
}

export function SectionHeading({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="section-heading"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>;
}

export function PanelNotice({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'orange' | 'cyan' }) {
  return <div className={`panel-notice panel-notice-${tone}`}>{tone === 'cyan' ? <ShieldCheck size={17} /> : <span className="notice-mark">i</span>}<div>{children}</div></div>;
}

export function DownloadButton({ children, onClick, disabled = false, className = '' }: { children: ReactNode; onClick: () => void; disabled?: boolean; className?: string }) {
  return <button type="button" className={`button button-primary ${className}`} onClick={onClick} disabled={disabled}><Download size={16} />{children}</button>;
}

export function ApprovalMark({ approved, small = false }: { approved: boolean; small?: boolean }) {
  return <span className={`approval-mark ${approved ? 'approved' : ''} ${small ? 'small' : ''}`}>{approved ? <Check size={13} /> : <span className="tiny-dot" />}{approved ? 'Одобрено автором' : 'На рассмотрении'}</span>;
}
