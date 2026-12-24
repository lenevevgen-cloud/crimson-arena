import { useCallback, useEffect, useMemo, useState } from 'react';
import { Archive, ArrowUpRight, Boxes, Check, CheckCircle2, ChevronDown, ChevronRight, CircleHelp, Download, Eye, FileText, Grid2X2, Layers3, Menu, Palette, ShieldCheck, X } from 'lucide-react';
import { THEMES, type Theme } from './data/project';
import { makeObjectPanel, auditImage, hashString } from './art/engine';
import { PixelLogo, Badge, DownloadMenu, IconButton, Modal, PanelNotice, Toast } from './components/ui';
import { ObjectCanvas } from './components/PixelCanvas';
import { SceneWorkspace, TileWorkspace, type ObjectSelection, type SectorFilter } from './components/SceneWorkspace';
import { OverviewPage, CatalogPage, PalettePage, DocumentPage, AuditPanel, type Page, type SceneMode } from './components/ProjectPages';
import { downloadDocument, downloadAuditCSV, downloadManifest, downloadProjectBundle, downloadPNG } from './lib/export';

type ModalType = 'review' | 'help' | 'object' | null;
type PaletteTab = 'palette' | 'rules' | 'audit';

const navigation: { id: Page; label: string; icon: typeof Layers3; count?: string }[] = [
  { id: 'overview', label: 'Обзор проекта', icon: Grid2X2 },
  { id: 'scenes', label: 'Сцены и декор', icon: Layers3, count: '10' },
  { id: 'catalog', label: 'Каталог объектов', icon: Boxes, count: '40' },
  { id: 'palette', label: 'Палитра и правила', icon: Palette },
  { id: 'document', label: 'Документ фазы 1', icon: FileText },
  { id: 'audit', label: 'Аудит материалов', icon: ShieldCheck, count: '42' },
];

const pageContent: Record<Page, { title: string; description: string; breadcrumb: string }> = {
  scenes: { title: 'Сцены и декор', description: 'Десять характеров. Один пепельный мир.', breadcrumb: 'Сцены и декор' },
  overview: { title: 'Пепельная арена', description: 'Концепция сцен и декора для десяти уровней.', breadcrumb: 'Обзор проекта' },
  catalog: { title: 'Каталог объектов', description: 'Сорок деталей, из которых складывается мир.', breadcrumb: 'Каталог объектов' },
  palette: { title: 'Палитра и правила', description: 'Точные цвета. Читаемые сцены. Проверяемые пиксели.', breadcrumb: 'Палитра и правила' },
  document: { title: 'Документ фазы 1', description: 'Вся концепция, каталоги и аудит в одном файле.', breadcrumb: 'Документ фазы 1' },
  audit: { title: 'Аудит материалов', description: 'Проверка палитры, сидов и каждого PNG.', breadcrumb: 'Аудит материалов' },
};

function initialApprovals(): number[] {
  try { const saved: unknown = JSON.parse(localStorage.getItem('ash-arena-approvals') || '[]'); return Array.isArray(saved) ? saved.filter((n): n is number => typeof n === 'number' && n >= 1 && n <= 10) : []; } catch { return []; }
}

export default function App() {
  const [page, setPage] = useState<Page>('scenes');
  const [sceneMode, setSceneMode] = useState<SceneMode>('scene');
  const [selectedLevel, setSelectedLevel] = useState(1);
  const [sector, setSector] = useState<SectorFilter>('ash');
  const [variant, setVariant] = useState(0);
  const [paletteTab, setPaletteTab] = useState<PaletteTab>('palette');
  const [approved, setApproved] = useState<number[]>(initialApprovals);
  const [mobileNav, setMobileNav] = useState(false);
  const [modal, setModal] = useState<ModalType>(null);
  const [objectSelection, setObjectSelection] = useState<ObjectSelection | null>(null);
  const [downloadOpen, setDownloadOpen] = useState(false);
  const [toast, setToast] = useState('');
  const [busy, setBusy] = useState<{ percent: number; label: string } | null>(null);
  const theme = THEMES[selectedLevel - 1];
  const content = pageContent[page];
  const notify = useCallback((message: string) => setToast(message), []);
  const closeModal = useCallback(() => setModal(null), []);
  const closeDownload = useCallback(() => setDownloadOpen(false), []);

  useEffect(() => { try { localStorage.setItem('ash-arena-approvals', JSON.stringify(approved)); } catch { /* Local persistence is optional. */ } }, [approved]);
  useEffect(() => { if (!toast || busy) return; const timer = setTimeout(() => setToast(''), 4200); return () => clearTimeout(timer); }, [toast, busy]);
  useEffect(() => { document.title = `${sceneMode === 'tiles' && page === 'scenes' ? 'Тайлы пола' : content.title} — Пепельная арена`; }, [content.title, page, sceneMode]);

  const selectTheme = useCallback((selected: Theme) => {
    setSelectedLevel(selected.level); setVariant(0);
    if (sector !== 'all' && selected.sector !== sector) setSector(selected.sector);
  }, [sector]);

  const selectSector = (next: SectorFilter) => {
    setSector(next);
    if (next !== 'all' && theme.sector !== next) { setSelectedLevel(next === 'ash' ? 1 : 6); setVariant(0); }
  };

  const navigate = useCallback((next: Page, mode?: SceneMode) => {
    setPage(next); if (next === 'scenes') setSceneMode(mode || 'scene'); if (next === 'palette') setPaletteTab('palette');
    setMobileNav(false); setDownloadOpen(false); window.scrollTo({ top: 0, behavior: 'smooth' });
  }, []);

  const navigatePalette = (tab: PaletteTab = 'palette') => { setPaletteTab(tab); setPage('palette'); setDownloadOpen(false); setMobileNav(false); window.scrollTo({ top: 0, behavior: 'smooth' }); };
  const selectObject = (selection: ObjectSelection) => { setObjectSelection(selection); setModal('object'); };

  const toggleApproval = (level: number) => {
    const exists = approved.includes(level);
    setApproved(previous => exists ? previous.filter(n => n !== level) : [...previous, level].sort((a,b) => a-b));
    notify(exists ? `Отметка уровня ${String(level).padStart(2,'0')} снята` : `Уровень ${String(level).padStart(2,'0')} отмечен автором`);
  };

  const approveCurrent = () => {
    const exists = approved.includes(selectedLevel);
    toggleApproval(selectedLevel);
    if (!exists) notify(`Эскиз «${theme.name}» одобрен локально автором`);
  };

  const downloadBundle = async () => {
    if (busy) return;
    setDownloadOpen(false); setBusy({ percent: 0, label: 'Подготовка генератора' }); setToast('Готовим материалы фазы 1');
    try { await downloadProjectBundle((percent, label) => setBusy({ percent, label }), approved); setBusy(null); setToast('Пакет готов: 42 PNG, Markdown и цветовой аудит'); }
    catch { setBusy(null); setToast('Не удалось собрать пакет. Попробуйте ещё раз.'); }
  };

  const saveDocument = () => { downloadDocument(); setDownloadOpen(false); notify('Документ фазы 1 сохранён в Markdown'); };
  const saveAudit = () => { downloadAuditCSV(); setDownloadOpen(false); notify('Полный цветовой аудит сохранён в CSV'); };
  const saveManifest = () => { downloadManifest(); setDownloadOpen(false); notify('Сиды, формулы и контрольные суммы сохранены в JSON'); };

  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (modal || page !== 'scenes' || downloadOpen) return;
      if ((event.target as HTMLElement)?.matches('input, textarea, select')) return;
      if (event.key === 'ArrowLeft' && selectedLevel > 1) { event.preventDefault(); selectTheme(THEMES[selectedLevel - 2]); }
      if (event.key === 'ArrowRight' && selectedLevel < 10) { event.preventDefault(); selectTheme(THEMES[selectedLevel]); }
    };
    document.addEventListener('keydown', key); return () => document.removeEventListener('keydown', key);
  }, [modal, page, downloadOpen, selectedLevel, selectTheme]);

  return <div className="app-shell">{mobileNav && <div className="sidebar-overlay" onClick={() => setMobileNav(false)} />}<aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}><div className="sidebar-brand"><button className="brand-button" onClick={() => navigate('overview')} aria-label="Пепельная арена — обзор"><PixelLogo /><span><strong>ПЕПЕЛЬНАЯ<br/>АРЕНА</strong><small>АРТ-ДИРЕКЦИЯ</small></span></button><IconButton label="Закрыть навигацию" className="mobile-nav-close" onClick={() => setMobileNav(false)}><X size={20}/></IconButton></div><div className="sidebar-project"><span className="project-mini-mark"><i/><i/><i/><i/></span><div><strong>CRIMSON ARENA</strong><small>Сцены и декорации</small></div><span className="project-version mono">01</span></div><div className="sidebar-navigation"><span className="nav-section-label">РАБОЧЕЕ ПРОСТРАНСТВО</span><nav aria-label="Разделы проекта">{navigation.slice(0,4).map(item => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => navigate(item.id)}><item.icon size={18}/><span>{item.label}</span>{item.count && <small>{item.count}</small>}{page === item.id && <i/>}</button>)}</nav><span className="nav-section-label materials-label">МАТЕРИАЛЫ</span><nav aria-label="Материалы проекта">{navigation.slice(4).map(item => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => { if(item.id === 'palette')navigatePalette();else navigate(item.id); }}><item.icon size={18}/><span>{item.label}</span>{item.count && <small>{item.count}</small>}{page === item.id && <i/>}</button>)}</nav></div><div className="sidebar-bottom"><button className="sidebar-help-link" onClick={() => setModal('help')}><CircleHelp size={16}/><span>Как пользоваться</span><ArrowUpRight size={13}/></button><div className="sidebar-phase-card"><div className="phase-card-top"><span className="phase-mini-icon"><FileText size={19}/></span><span><small>ТЕКУЩАЯ ФАЗА</small><strong>Эскизы и документ</strong></span></div><p>Полные арт-модули —<br/>только после ок автора.</p><button onClick={() => setModal('review')}><span className="phase-status-dot"/>Авторский просмотр <ArrowUpRight size={13}/></button></div><div className="sidebar-footer"><span><i/>Локальный проект</span><span className="mono">v1.0</span></div></div></aside><div className="main-shell"><header className="topbar"><div className="breadcrumbs"><IconButton label="Открыть навигацию" className="mobile-nav-trigger" onClick={() => setMobileNav(true)}><Menu size={21}/></IconButton><span className="breadcrumb-home"><Grid2X2 size={14}/></span><span>Проект</span><ChevronRight size={12}/><strong>{page === 'scenes' && sceneMode === 'tiles' ? 'Тайлы пола' : content.breadcrumb}</strong></div><div className="topbar-right"><span className="saved-status"><CheckCircle2 size={13}/>Сохранено локально</span><button className="review-status-button" onClick={() => setModal('review')}><Badge tone={approved.length === 10 ? 'cyan' : 'orange'} dot>{approved.length === 10 ? 'Эскизы одобрены' : 'На рассмотрении'}</Badge></button><IconButton label="Помощь по проекту" onClick={() => setModal('help')}><CircleHelp size={18}/></IconButton></div></header><main className="main-content"><div className="page-heading"><div><span className="eyebrow"><i className="tiny-orange-square"/>АРТ-КОНЦЕПЦИЯ <span>/ ФАЗА 01</span></span><h1>{page === 'scenes' && sceneMode === 'tiles' ? 'Тайлы пола' : content.title}</h1><p>{page === 'scenes' && sceneMode === 'tiles' ? 'Одна палитра. Десять фактур. Три раскладки на тему.' : content.description}</p></div><div className="page-heading-actions"><button className="button button-secondary document-shortcut" onClick={() => page === 'document' ? setModal('review') : navigate('document')}><FileText size={15}/>{page === 'document' ? 'Авторский просмотр' : 'Документ'}</button><div className="download-control"><button className="button button-primary" data-download-trigger onClick={() => setDownloadOpen(!downloadOpen)} disabled={!!busy}><Download size={16}/><span>{busy ? 'Собираем…' : 'Скачать материалы'}</span><ChevronDown size={14}/></button><DownloadMenu open={downloadOpen} onClose={closeDownload} onBundle={downloadBundle} onDocument={saveDocument} onAudit={saveAudit} onManifest={saveManifest} busy={!!busy}/></div></div></div><div className="project-metadata"><div><span><b>10</b> уровней</span><i/><span><b>10</b> тем</span><i/><span><b>40</b> объектов</span><i/><span className="no-collisions"><ShieldCheck size={13}/>Без коллизий</span></div><span className="project-metadata-note">ОДИН ДОКУМЕНТ <i/> 42 PNG</span></div><div className="workspace-tabs" role="tablist" aria-label="Представление проекта"><button role="tab" aria-selected={page === 'scenes' && sceneMode === 'scene'} className={page === 'scenes' && sceneMode === 'scene' ? 'active' : ''} onClick={() => navigate('scenes','scene')}><Layers3 size={16}/><span>Сцены уровней</span><small>10</small></button><button role="tab" aria-selected={page === 'scenes' && sceneMode === 'tiles'} className={page === 'scenes' && sceneMode === 'tiles' ? 'active' : ''} onClick={() => navigate('scenes','tiles')}><Grid2X2 size={16}/><span>Тайлы пола</span><small>30</small></button><button role="tab" aria-selected={page === 'catalog'} className={page === 'catalog' ? 'active' : ''} onClick={() => navigate('catalog')}><Boxes size={16}/><span>Каталог объектов</span><small>40</small></button><button role="tab" aria-selected={page === 'palette' || page === 'audit'} className={page === 'palette' || page === 'audit' ? 'active' : ''} onClick={() => navigatePalette()}><Palette size={16}/><span>Палитра и правила</span></button><span className="workspace-phase"><span/>ТОЛЬКО ДЕКОР</span></div><div className="page-body" key={page + (page === 'scenes' ? sceneMode : '')}>{page === 'scenes' && sceneMode === 'scene' && <SceneWorkspace theme={theme} onSelect={selectTheme} sector={sector} onSector={selectSector} approved={approved} onApprove={approveCurrent} onObject={selectObject} onCatalog={() => navigate('catalog')} onPalette={() => navigatePalette()} onMessage={notify}/>} {page === 'scenes' && sceneMode === 'tiles' && <TileWorkspace theme={theme} onSelect={selectTheme} sector={sector} onSector={selectSector} variant={variant} onVariant={setVariant} approved={approved} onMessage={notify} onPalette={() => navigatePalette()}/>} {page === 'overview' && <OverviewPage approvedCount={approved.length} onNavigate={navigate} onBundle={downloadBundle}/>} {page === 'catalog' && <CatalogPage onObject={selectObject} onMessage={notify}/>} {page === 'palette' && <PalettePage initialTab={paletteTab} onDocument={() => navigate('document')} onMessage={notify}/>} {page === 'document' && <DocumentPage approvedCount={approved.length} onReview={() => setModal('review')} onTheme={selected => {selectTheme(selected);navigate('scenes','scene');}} onMessage={notify}/>} {page === 'audit' && <AuditPanel standalone onMessage={notify}/>}</div><footer className="main-footer"><span>ПЕПЕЛЬНАЯ АРЕНА <i/> ФАЗА 01</span><p>Материалы для авторского просмотра. Код игры не изменён.</p><span className="mono">v1.0</span></footer></main></div>{toast && <Toast message={toast} onClose={() => setToast('')} busy={busy}/>} {modal === 'review' && <Modal title="Авторский просмотр" eyebrow="ПЕПЕЛЬНАЯ АРЕНА / ФАЗА 01" onClose={closeModal}><p className="modal-intro">Отметьте просмотренные эскизы. Это локальный статус в вашем браузере — код игры и арт-модули не изменяются.</p><div className="review-modal-progress"><span>Просмотрено <strong>{approved.length} из 10</strong></span><div className="progress-track"><i style={{width:`${approved.length*10}%`}}/></div></div><div className="review-scene-list">{THEMES.map(t => <button className={approved.includes(t.level)?'approved':''} key={t.id} onClick={() => toggleApproval(t.level)}><span className="review-level-number">{String(t.level).padStart(2,'0')}</span><span className="review-scene-name"><strong>{t.name}</strong><small className="mono">{t.id}</small></span><span className="review-scene-status">{approved.includes(t.level)?<><CheckCircle2 size={14}/>Одобрено</>:<><i/>На рассмотрении</>}</span></button>)}</div><PanelNotice tone="cyan"><strong>Фаза 2 — только после отдельного ок автора</strong><p>Здесь создаются только эскизы и документ. Шесть точных игровых баз, формулы пола и трактовка золотой окантовки требуют авторского решения.</p></PanelNotice><div className="modal-actions"><button className="text-link" onClick={()=>{setApproved([]);notify('Локальные отметки сброшены');}}>Сбросить отметки</button><button className="button button-primary" onClick={downloadBundle} disabled={!!busy}><Archive size={16}/>Скачать материалы</button></div></Modal>} {modal === 'help' && <Modal title="Пространство для авторского просмотра" eyebrow="КАК ПОЛЬЗОВАТЬСЯ" onClose={closeModal}><div className="help-steps"><div><span>01</span><strong>Выберите сцену</strong><p>Пять уровней пепельного сектора и пять уровней глубин. Стрелки ← → переключают уровни.</p></div><div><span>02</span><strong>Рассмотрите декор</strong><p>Включайте зоны, увеличивайте PNG и нажимайте на объекты. На листе есть крупный вид, масштаб 1:1 и силуэт.</p></div><div><span>03</span><strong>Проверьте и сохраните</strong><p>Выберите один из трёх рисунков пола, отметьте эскизы и скачайте пакет с Markdown и цветовым аудитом.</p></div></div><PanelNotice tone="orange"><strong>Что является схемой, а не данными игры</strong><p>Размеры кадра, координаты препятствий и точка старта условные: доступ к игровому коду не предоставлен. Габариты и количество ящиков и колонн взяты из задания.</p></PanelNotice><div className="help-shortcuts"><span><Eye size={15}/>1 px · nearest-neighbor</span><span><ShieldCheck size={15}/>Без новых коллизий</span></div><div className="modal-actions"><span className="mono">ФАЗА 1 / РЕДАКЦИЯ 1.0</span><button className="button button-primary" onClick={closeModal}>Понятно <Check size={15}/></button></div></Modal>} {modal === 'object' && objectSelection && <ObjectDetails selection={objectSelection} onClose={closeModal} onMessage={notify}/>}</div>;
}

function ObjectDetails({ selection, onClose, onMessage }: { selection: ObjectSelection; onClose: () => void; onMessage: (message: string) => void }) {
  const {theme,object}=selection;
  const image=useMemo(()=>makeObjectPanel(theme,object),[theme,object]);
  const audit=useMemo(()=>auditImage(image),[image]);
  const seed=(theme.seed^hashString(object.id))>>>0;
  const save=async()=>{await downloadPNG(image,`${theme.id}-${object.id}.png`);onMessage('Объект PNG и цветовой список сохранены');};
  return <Modal title={object.name} eyebrow={`${String(theme.level).padStart(2,'0')} / ${theme.id} / ДЕКОР`} onClose={onClose} size="large"><div className="object-detail-meta"><Badge tone={object.role==='Зона'?'orange':'neutral'}>{object.role}</Badge><span className="mono">{object.w} × {object.h} px</span><span><ShieldCheck size={14}/>Без коллизий</span></div><div className="object-specimen-grid"><div><span className="technical-label">КРУПНО · ×4</span><div className="object-specimen large"><ObjectCanvas theme={theme} object={object}/></div></div><div><span className="technical-label">В ИГРЕ · 1:1</span><div className="object-specimen native"><ObjectCanvas theme={theme} object={object}/></div></div><div><span className="technical-label">СИЛУЭТ · ОДНА ЗАЛИВКА</span><div className="object-specimen large silhouette"><ObjectCanvas theme={theme} object={object} silhouette/></div></div></div><div className="object-detail-description"><div><h3>Силуэт</h3><p>{object.silhouette}</p></div><div><h3>Размещение</h3><p>{object.placement}</p></div></div><PanelNotice tone="cyan"><strong>Визуальный объект, не препятствие</strong><p>Размер {object.w} × {object.h} px указан для эскиза. Объект не блокирует движение. Свет сверху-слева, контур 1 px.</p></PanelNotice><div className="object-audit-summary"><span><CheckCircle2 size={14}/>{audit.counts.length} цветов · 0 вне палитры</span><code>SEED 0x{seed.toString(16).toUpperCase()}</code></div><details className="color-checklist"><summary>Контрольный список цветов <ChevronDown size={13}/></summary><code>{audit.oneLine}</code></details><div className="modal-actions"><span className="mono">{theme.id} / {object.id}</span><button className="button button-primary" onClick={save}><Download size={16}/>Скачать PNG</button></div></Modal>;
}
