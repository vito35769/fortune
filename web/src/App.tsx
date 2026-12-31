import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { ArrowDown, ArrowLeft, ArrowUpRight, BookOpen, CalendarDays, ChevronLeft, ChevronRight, Compass, Heart, History, Menu, Moon, Pause, Play, RefreshCw, Sparkles, Sun, Users, Wallet, Wind, X, BriefcaseBusiness, Settings } from 'lucide-react';

type Kind = 'day' | 'week' | 'month';
type Chapter = 'home' | Kind;
const chapters: Chapter[] = ['home', 'day', 'week', 'month'];
type Panel = 'reading' | 'history' | 'about' | 'menu' | 'settings' | null;
type Report = { kind: Kind; start: string; end: string; created_at: string; markdown: string; sections: Record<string, string> };
type Snapshot = { date: string; revision: string | null; revisions: string[]; reports: Report[]; history: Omit<Report, 'markdown' | 'sections'>[]; sync: { errors: number } };
type Scene = { name: string; poster: string; desktop: string; mobile: string };
const localMedia = import.meta.glob<{ scenes: Scene[] }>('./.cache/media-manifest.json', {
  eager: true, import: 'default',
});
const bundledMedia = import.meta.glob<{ scenes: Scene[] }>('./.cache/bundled-scenes.json', {
  eager: true, import: 'default',
});
const videos = Object.values(localMedia)[0]?.scenes ?? Object.values(bundledMedia)[0]?.scenes ?? [];
const labels = ['總體', '幸運香氣', '財運', '愛情', '人際', '工作／學業', '幸運色', '注意事項'];
const sectionIcons = [Compass, Wind, Wallet, Heart, Users, BriefcaseBusiness, Sun, Sparkles];
const kindLabels: Record<Kind, string> = { day: '每日運勢', week: '本週運勢', month: '本月運勢' };
const readingCopy: Record<Kind, { eyebrow: string; title: string; emphasis: string; subtitle: string; label: string; unit: string; reset: string }> = {
  day: { eyebrow: 'YOUR DAILY HOROSCOPE', title: 'Today, at ', emphasis: 'your pace.', subtitle: '慢慢來，今天有今天的節奏。', label: '日運勢', unit: '天', reset: '今天' },
  week: { eyebrow: 'YOUR WEEKLY HOROSCOPE', title: 'A little space ', emphasis: 'to grow.', subtitle: '給這一週，一點從容前行的空間。', label: '週運勢', unit: '週', reset: '本週' },
  month: { eyebrow: 'YOUR MONTHLY HOROSCOPE', title: 'Let life ', emphasis: 'unfold.', subtitle: '把目光放遠，讓這個月慢慢展開。', label: '月運勢', unit: '月', reset: '本月' },
};
const sectionTitle = (label: string) => label === '幸運香氣' ? '香氛' : label === '幸運色' ? '顏色' : label;
function periodFor(value: string, kind: Kind) {
  const start = new Date(value + 'T12:00:00Z');
  const end = new Date(start);
  if (kind === 'week') {
    start.setUTCDate(start.getUTCDate() - (start.getUTCDay() + 6) % 7);
    end.setTime(start.getTime()); end.setUTCDate(end.getUTCDate() + 6);
  } else if (kind === 'month') {
    start.setUTCDate(1); end.setUTCMonth(end.getUTCMonth() + 1, 0);
  }
  return { start: start.toISOString().slice(0, 10), end: end.toISOString().slice(0, 10) };
}
function shiftPeriod(value: string, kind: Kind, offset: number) {
  const next = new Date(value + 'T12:00:00Z');
  if (kind === 'month') {
    const day = next.getUTCDate();
    next.setUTCDate(1); next.setUTCMonth(next.getUTCMonth() + offset);
    const last = new Date(next.getTime()); last.setUTCMonth(last.getUTCMonth() + 1, 0);
    next.setUTCDate(Math.min(day, last.getUTCDate()));
  } else next.setUTCDate(next.getUTCDate() + offset * (kind === 'week' ? 7 : 1));
  return next.toISOString().slice(0, 10);
}
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Taipei', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const displayDate = (value: string) => value.replaceAll('-', ' / ');
const timestamp = (value: string) => new Date(value).toLocaleString('zh-TW', { timeZone: 'Asia/Taipei', hour12: false });

export default function App() {
  const [page, setPage] = useState<Chapter>('home');
  const activeVideo = chapters.indexOf(page);
  const chapterRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const dailyScroll = useRef<HTMLDivElement>(null);
  const chapterHero = useRef<HTMLElement>(null);
  const coverEntry = useRef<HTMLFormElement>(null);
  const chapterNavigation = useRef<HTMLDivElement>(null);
  const videoRefs = useRef<(HTMLVideoElement | null)[]>([]);
  const [paused, setPaused] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [requestedScenes, setRequestedScenes] = useState<number[]>([0]);
  const [scenic, setScenic] = useState(false);
  const [idle, setIdle] = useState(false);
  useEffect(() => {
    if (!scenic) { setIdle(false); return; }
    let timer: number;
    function reveal() {
      setIdle(false);
      window.clearTimeout(timer);
      timer = window.setTimeout(() => setIdle(true), 3600);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') setScenic(false);
      reveal();
    }
    reveal();
    window.addEventListener('keydown', onKey);
    window.addEventListener('pointermove', reveal);
    window.addEventListener('pointerdown', reveal);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('pointermove', reveal);
      window.removeEventListener('pointerdown', reveal);
    };
  }, [scenic]);
  const [visitedScenes, setVisitedScenes] = useState<number[]>([0]);
  const [videoReady, setVideoReady] = useState<boolean[]>([false, false, false, false]);
  const [mobileMedia] = useState(() => window.matchMedia('(max-width: 767px)').matches || Boolean((navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData));
  const [mediaFailed, setMediaFailed] = useState<boolean[]>([false, false, false, false]);
  const [date, setDate] = useState(today);
  const kind: Kind = page === 'home' ? 'day' : page;
  const [revision, setRevision] = useState('');
  const [data, setData] = useState<Snapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const [panel, setPanel] = useState<Panel>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  const report = data?.reports.find(item => item.kind === kind);

  useLayoutEffect(() => {
    const hero = chapterHero.current;
    const entry = coverEntry.current;
    const navigation = chapterNavigation.current;
    if (!hero || !entry || !navigation) return;
    let disposed = false;
    const alignNavigation = () => {
      if (disposed) return;
      // Layout offsets ignore the cover's exit animation, keeping both endpoints stable.
      let entryBottom = entry.offsetTop + entry.offsetHeight;
      let ancestor = entry.offsetParent as HTMLElement | null;
      while (ancestor && ancestor !== hero) {
        entryBottom += ancestor.offsetTop;
        ancestor = ancestor.offsetParent as HTMLElement | null;
      }
      navigation.style.setProperty('--cover-nav-shift', `${Math.min(0, entryBottom + 12 - navigation.offsetTop)}px`);
    };
    const observer = new ResizeObserver(alignNavigation);
    observer.observe(hero);
    observer.observe(entry);
    observer.observe(navigation);
    void document.fonts.ready.then(alignNavigation);
    alignNavigation();
    return () => { disposed = true; observer.disconnect(); };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setError(''); setData(null);
    const params = new URLSearchParams({ date });
    if (revision) params.set('revision', revision);
    fetch('/api/reports?' + params, { signal: controller.signal })
      .then(response => { if (!response.ok) throw new Error('fetch'); return response.json(); })
      .then((value: Snapshot) => { setData(value); setLoading(false); })
      .catch(reason => { if (reason.name !== 'AbortError') { setError('暫時無法讀取星語，請再試一次。'); setLoading(false); } });
    return () => controller.abort();
  }, [date, revision, refresh]);
  useEffect(() => {
    const update = () => { if (!document.hidden) setRefresh(value => value + 1); };
    document.addEventListener('visibilitychange', update);
    return () => document.removeEventListener('visibilitychange', update);
  }, []);
  useEffect(() => {
    if (paused || !videos.length) { videoRefs.current.forEach(video => video?.pause()); return; }
    if (!requestedScenes.includes(activeVideo)) {
      setRequestedScenes(previous => previous.includes(activeVideo) ? previous : [...previous, activeVideo]);
      return;
    }
    videoRefs.current[activeVideo]?.play().catch(() => {});
    // Let the outgoing scene keep moving throughout its one-second crossfade.
    const fade = window.setTimeout(() => {
      videoRefs.current.forEach((video, index) => { if (index !== activeVideo) video?.pause(); });
    }, 1000);
    return () => window.clearTimeout(fade);
  }, [paused, activeVideo, requestedScenes]);
  useEffect(() => {
    setVisitedScenes(previous => previous.includes(activeVideo) ? previous : [...previous, activeVideo]);
  }, [activeVideo]);
  useEffect(() => { dailyScroll.current?.scrollTo({ top: 0 }); }, [date, revision, page]);
  useEffect(() => {
    if (panel && !dialog.current?.open) dialog.current?.showModal();
    if (!panel && dialog.current?.open) { dialog.current.close(); opener.current?.focus(); }
  }, [panel]);
  function openPanel(next: Panel, nextKind?: Kind) {
    if (next === 'reading') {
      setPage(nextKind || kind); setPanel(null); return;
    }
    if (!panel) opener.current = document.activeElement as HTMLElement;
    setPanel(next);
  }
  function selectChapter(index: number) {
    setPage(chapters[index]);
    setPanel(null);
  }
  useEffect(() => {
    const navigate = (event: KeyboardEvent) => {
      if (panel || event.defaultPrevented || event.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
      const target = event.target;
      if (target instanceof HTMLElement && (target.isContentEditable || target.closest('input, textarea, select, [role="slider"], [role="spinbutton"], [role="combobox"], dialog'))) return;
      event.preventDefault();
      const next = Math.max(0, Math.min(chapters.length - 1, activeVideo + (event.key === 'ArrowRight' ? 1 : -1)));
      if (next === activeVideo) return;
      // Move focus out of content that will become inert after switching.
      if (target instanceof HTMLElement && target.closest('[role="tabpanel"]')) chapterRefs.current[next]?.focus();
      setPage(chapters[next]);
    };
    window.addEventListener('keydown', navigate);
    return () => window.removeEventListener('keydown', navigate);
  }, [activeVideo, panel]);
  function openToday() { setDate(today()); openPanel('reading', 'day'); }

  return <main className={`cinema ${scenic ? 'scenic' : ''} relative isolate h-dvh w-full overflow-hidden bg-black text-white ${page !== 'home' ? 'daily-page' : ''} ${page === 'week' ? 'scene-light' : ''} ${paused ? 'motion-paused' : ''}`}>
    <div className="scenery absolute inset-0" aria-hidden="true">
      {chapters.map((chapter, index) => <div key={chapter}
        className={`landscape-fallback scene-layer scene-${index} ${index === activeVideo ? 'is-active' : ''}`}>
        <span className="celestial-body" />
      </div>)}
      {videos.map((video, index) => <div key={video.name} className={`scene-layer film-${video.name} ${index === activeVideo ? 'is-active' : ''}`}>
        <img className="scene-poster" src={index === activeVideo || visitedScenes.includes(index) ? video.poster : undefined} alt="" decoding="async" fetchPriority={index === 0 ? 'high' : 'auto'} />
        <video ref={element => { videoRefs.current[index] = element; }}
          className={`landscape-video ${videoReady[index] && !mediaFailed[index] ? 'is-ready' : ''}`}
          src={requestedScenes.includes(index) ? (mobileMedia ? video.mobile : video.desktop) : undefined}
          muted loop playsInline preload={requestedScenes.includes(index) ? 'auto' : 'none'}
          onPlaying={event => {
            const markReady = () => setVideoReady(previous => previous[index] ? previous : previous.map((value, i) => i === index ? true : value));
            if (typeof event.currentTarget.requestVideoFrameCallback === 'function') event.currentTarget.requestVideoFrameCallback(markReady);
            else markReady();
          }}
          onError={() => setMediaFailed(previous => previous[index] ? previous : previous.map((value, i) => i === index ? true : value))} />
      </div>)}
      <div className="landscape-shade" />
    </div>
    <div className="window-overlay fallback-frame" aria-hidden="true" />

    <div className="content-layer relative z-10 flex h-full flex-col">
      <header className="topbar flex items-center justify-between">
        <button className="brand" onClick={() => { setPage('home'); setPanel(null); }} aria-label="Fortune 首頁">Fortune<span className="brand-dot">✧</span></button>
        <nav className="desktop-nav liquid-glass items-center rounded-full" aria-label="主要導覽">
          {(['Home', 'Daily', 'Weekly', 'Monthly'] as const).map((label, index) => <button key={label} aria-current={activeVideo === index ? 'page' : undefined} onClick={() => selectChapter(index)}>{label}</button>)}
          <button className="settings-button" onClick={() => openPanel('settings')} aria-label="開啟設定" title="Settings"><Settings size={18} strokeWidth={1.4} /></button>
        </nav>
        <button className={`mobile-toggle liquid-glass rounded-full ${panel === 'menu' ? 'is-open' : ''}`} onClick={() => openPanel('menu')} aria-label="開啟選單" aria-expanded={panel === 'menu'}><Menu className="menu-icon" size={22} /><X className="close-icon" size={22} /></button>
      </header>

      <section ref={chapterHero} className="hero chapter-hero flex flex-1 flex-col items-center text-center" aria-label="星語主頁">
        <div className="chapter-stage">
          <div id="chapter-home" role="tabpanel" aria-labelledby="tab-home" aria-hidden={page !== 'home'} inert={page !== 'home'} className={`cover-content ${page === 'home' ? 'chapter-visible' : ''}`}>
            <div className="hero-intro"><span className="hairline" /><span>ASTROLOGY FOR YOUR EVERYDAY</span><span className="hairline" /></div>
            <div className="hero-badge liquid-glass rounded-full"><Sparkles size={13} strokeWidth={1.5} /><span>留一點時間，給自己</span></div>
            <h1>Read the stars.<br />Find <em>your rhythm.</em></h1>
            <p className="hero-description">讀一段運勢，也留一點時間聽聽自己。<br />今天，照著你的步調走。</p>
            <form ref={coverEntry} className="reading-entry liquid-glass flex items-center rounded-full" onSubmit={event => { event.preventDefault(); openPanel('reading', 'day'); }}>
              <label className="hero-date"><CalendarDays size={16} strokeWidth={1.5} /><span className="sr-only">選擇運勢日期</span><input aria-label="選擇運勢日期" type="date" value={date} required onChange={event => { if (event.target.value) setDate(event.target.value); }} /></label>
              <button className="solid-button" type="submit">閱讀我的運勢 <ArrowUpRight size={16} /></button>
            </form>
          </div>

          {(['day', 'week', 'month'] as Kind[]).map(reportKind => {
            const copy = readingCopy[reportKind];
            const reading = data?.reports.find(item => item.kind === reportKind);
            const period = reading || periodFor(date, reportKind);
            const rangeLabel = displayDate(period.start) + (period.start !== period.end ? ' — ' + displayDate(period.end) : '');
            return (
          <section key={reportKind} id={`chapter-${reportKind}`} role="tabpanel" aria-labelledby={`tab-${reportKind}`} aria-hidden={page !== reportKind} inert={page !== reportKind} className={`daily-content ${page === reportKind ? 'chapter-visible' : ''}`}>
            <header className="daily-heading">
              <p className="daily-eyebrow">{copy.eyebrow}</p>
              <h2>{copy.title}<em>{copy.emphasis}</em></h2>
              <p className="daily-subtitle">{copy.label} <span>／</span> {copy.subtitle}</p>
            </header>
            <div className="daily-toolbar">
              <div className="daily-date-control liquid-glass">
                <button onClick={() => setDate(shiftPeriod(date, reportKind, -1))} aria-label={`前一${copy.unit}`}><ChevronLeft size={16} /></button>
                <label><CalendarDays size={13} /><span className="sr-only">{copy.label}日期</span><input type="date" aria-label={`${copy.label}日期`} value={date} onChange={event => { if (event.target.value) setDate(event.target.value); }} /></label>
                <button onClick={() => setDate(shiftPeriod(date, reportKind, 1))} aria-label={`後一${copy.unit}`}><ChevronRight size={16} /></button>
              </div>
              <div className="daily-tools"><button onClick={() => setDate(today())}>{copy.reset}</button><span className="daily-tool-divider" /><button onClick={() => openPanel('history')}><History size={13} />手札</button><button className={loading ? 'loading' : ''} disabled={loading} onClick={() => setRefresh(value => value + 1)} aria-label={`重新整理${copy.label}`}><RefreshCw size={13} /></button></div>
            </div>
            <p className="chapter-period">{rangeLabel}<span>Asia/Taipei{reportKind === 'week' ? ' · 週一至週日' : ''}</span></p>
            <div className="daily-scroll" ref={page === reportKind ? dailyScroll : undefined} tabIndex={page === reportKind ? 0 : -1} aria-label={`${copy.label}內容`} aria-busy={loading}>
              <div className="daily-status" role="status" aria-live="polite">{loading ? '正在翻開這段日子的星語…' : error || (data?.sync.errors ? '部分報告無法讀取，以下顯示已保存內容。' : '')}</div>
              {loading && <div className="daily-wait liquid-glass"><Sparkles size={25} strokeWidth={1} /><p>給自己，留一點空白。</p><span>正在讀取運勢</span></div>}
              {!loading && error && <div className="daily-wait liquid-glass"><Wind size={28} strokeWidth={1} /><p>星語暫時還沒抵達。</p><button className="daily-outline-button" onClick={() => setRefresh(value => value + 1)}>再試一次 <RefreshCw size={13} /></button></div>}
              {!loading && !error && (reading ? <>
                <div className="daily-grid">
                  {labels.map((label, index) => { const Icon = sectionIcons[index]; return <article className={`daily-card liquid-glass ${(label === '總體' || label === '注意事項') ? 'daily-overview' : ''}`} key={label}>
                    <div className="daily-card-heading"><Icon size={16} strokeWidth={1.3} /><h3>{sectionTitle(label)}</h3><span>0{index + 1}</span></div>
                    <p>{reading.sections[label] || '此份報告未提供此欄位內容。'}</p>
                  </article>; })}
                </div>
              </> : <div className="daily-wait liquid-glass"><Moon size={30} strokeWidth={1} /><p>這段日子，還有待書寫。</p><span>{rangeLabel}<br />這段期間的{copy.label}尚未生成。</span><button className="daily-outline-button" onClick={() => openPanel('history')}>翻開已有的星語 <ArrowUpRight size={14} /></button></div>)}
            </div>
          </section>
            );
          })}
        </div>
        <div ref={chapterNavigation} className="chapter-navigation">
          <div className="scene-switcher chapter-switcher" role="tablist" aria-label="星語分頁">
            {(['Home', 'Daily', 'Weekly', 'Monthly'] as const).map((label, index) => <button key={label} ref={element => { chapterRefs.current[index] = element; }} id={`tab-${index === 0 ? 'home' : index === 1 ? 'day' : index === 2 ? 'week' : 'month'}`} role="tab" aria-selected={index === activeVideo} aria-controls={`chapter-${chapters[index]}`} tabIndex={index === activeVideo ? 0 : -1} onClick={() => selectChapter(index)} onPointerEnter={() => setVisitedScenes(previous => previous.includes(index) ? previous : [...previous, index])} onFocus={() => setVisitedScenes(previous => previous.includes(index) ? previous : [...previous, index])} onKeyDown={event => {
              if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.nativeEvent.isComposing || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
              event.preventDefault();
              const next = event.key === 'Home' ? 0 : event.key === 'End' ? 3 : Math.max(0, Math.min(chapters.length - 1, index + (event.key === 'ArrowRight' ? 1 : -1)));
              selectChapter(next); chapterRefs.current[next]?.focus();
            }} className={index === activeVideo ? 'active' : ''}><span className="scene-index">0{index + 1}</span>{label}</button>)}
          </div>
          <p className="scene-caption">{page === 'home' ? '讓星辰作伴，照自己的步調走。' : '星象是一種提醒，生活的方向由你決定。'}</p>
        </div>
      </section>

      <footer className="bottom-bar">
        <div className="bottom-note"><span className="live-dot" /> YOUR OWN LITTLE UNIVERSE</div>
        <div className="bottom-facts"><span>日・週・月的陪伴</span><i /><button onClick={() => openPanel('history')}>{data ? `${data.history.length} 篇星語手札` : '你的星語手札'}</button><i /><button onClick={() => openPanel('about')}>給生活的靈感，不是預言 <ArrowUpRight size={11} /></button></div>
        <button className="pause-button liquid-glass" onClick={() => setPaused(value => !value)} aria-label={paused ? '播放背景動畫' : '暫停背景動畫'}>{paused ? <Play size={13} /> : <Pause size={13} />}<span>{paused ? 'PLAY' : 'PAUSE'}</span></button>
      </footer>
    </div>

    <div id="focusbar" className={idle ? 'idle' : ''}>
      {scenic && ['首頁','日運','週運','月運'].map((label,i) =>
        <button type="button" key={label} className={activeVideo===i?'active':''}
          aria-pressed={activeVideo===i} onClick={()=>selectChapter(i)}>{label}</button>)}
      {scenic && <button type="button" onClick={()=>setPaused(value=>!value)}>{paused?'播放':'暫停'}</button>}
      <button type="button" onClick={()=>setScenic(value=>!value)}>{scenic?'回到頁面':'只看風景'}</button>
    </div>
    <dialog ref={dialog} className={`reading-dialog ${panel === 'menu' ? 'menu-dialog' : ''} ${panel === 'history' || panel === 'about' || panel === 'settings' ? 'cinematic-dialog' : ''} ${panel === 'about' || panel === 'settings' ? 'perspective-dialog' : ''}`} onCancel={() => setPanel(null)} onClick={event => { if (event.target === event.currentTarget) setPanel(null); }} aria-labelledby="dialog-title">
      <div className="dialog-surface">
        <div className="dialog-topline"><span className="dialog-brand">Fortune / <span>{panel === 'menu' ? 'Explore' : panel === 'history' ? 'Your journal' : panel === 'about' ? 'A gentle reminder' : panel === 'settings' ? 'Settings' : 'Your reading'}</span></span><button className="icon-button" onClick={() => setPanel(null)} aria-label="關閉"><X size={21} /></button></div>
        {panel === 'menu' ? <div className="mobile-menu-content"><h2 id="dialog-title" className="sr-only">導覽選單</h2>{(['Home', 'Daily', 'Weekly', 'Monthly'] as const).map((label, index) => <button key={label} aria-current={activeVideo === index ? 'page' : undefined} onClick={() => selectChapter(index)}>{label}<ArrowUpRight /></button>)}<button onClick={() => openPanel('settings')}>Settings <Settings size={23} /></button><span>LET THE WORLD WAIT A LITTLE.</span></div> : <div className="dialog-scroll">
          {panel === 'settings' ? <div className="about-content settings-content"><Settings size={26} strokeWidth={1} /><p className="eyebrow">MAKE YOURSELF AT HOME</p><h2 id="dialog-title">Your space.<br /><em>Your rhythm.</em></h2><p className="dialog-subtitle">設定，為你的步調留個位置。</p><p>更多個人化選項將在這裡與你見面。</p><button className="ink-button" onClick={() => setPanel(null)}>回到風景 <ArrowUpRight size={16} /></button></div> : panel === 'about' ? <div className="about-content"><Sparkles size={26} strokeWidth={1} /><p className="eyebrow">A LITTLE PERSPECTIVE</p><h2 id="dialog-title">A little guidance.<br /><em>Your own way.</em></h2><p className="dialog-subtitle">星辰給靈感，生活由你決定。</p><p>這裡保存你的每日、每週與每月運勢。你可以把它當成一個停下來的邀請，整理想法、照顧感受，也為今天留下一點不同的可能。</p><p>占星解讀作為反思參考，不代表經過驗證的事件預測。色彩與香氣是象徵性的趣味搭配。每份報告的計算依據與限制，都保留在完整原文裡。</p><button className="ink-button" onClick={openToday}>讀一段今日星語 <ArrowUpRight size={16} /></button></div> : <>
            <div className="reader-heading"><div><p className="eyebrow">{panel === 'history' ? 'COLLECTING LITTLE MOMENTS' : 'MAKE ROOM FOR YOURSELF'}</p><h2 id="dialog-title">{panel === 'history' ? <>Pages of <em>your days.</em></> : '屬於你的，一段星語。'}</h2>{panel === 'history' && <p className="dialog-subtitle">把日子，留成一頁頁。回到某一天，重讀當時的星語。</p>}</div><button className={`icon-button refresh-button ${loading ? 'loading' : ''}`} disabled={loading} onClick={() => setRefresh(value => value + 1)} aria-label="重新整理報告"><RefreshCw size={17} /></button></div>
            <div className="reader-toolbar"><div className="period-tabs" role="group" aria-label="報告期間">{(['day', 'week', 'month'] as Kind[]).map(value => <button key={value} aria-pressed={panel === 'reading' && kind === value} onClick={() => openPanel('reading', value)}>{kindLabels[value]}</button>)}</div><label className="reader-date"><CalendarDays size={15} /><span className="sr-only">報告日期</span><input type="date" aria-label="報告日期" value={date} onChange={event => { if (event.target.value) setDate(event.target.value); }} /></label></div>
            <div className="reader-status" role="status" aria-live="polite">{loading ? '正在翻開你的星語…' : error || (data?.sync.errors ? '部分報告無法讀取，以下顯示已保存內容。' : '')}</div>
            {!loading && !error && panel === 'reading' && (report ? <>
              <div className="report-meta"><span>{kindLabels[kind]} <span className="meta-dot">/</span> {report.start}{report.end !== report.start ? ` — ${report.end}` : ''}</span><span>台北時間</span></div>
              <div className="reading-grid">{labels.map((label, index) => { const Icon = sectionIcons[index]; return <article className={`reading-card ${(label === '總體' || label === '注意事項') ? 'reading-overview' : ''}`} key={label}><div className="card-title"><Icon size={17} strokeWidth={1.4} /><h3>{sectionTitle(label)}</h3><span>0{index + 1}</span></div><p>{report.sections[label] || '此份報告未提供此欄位內容。'}</p></article>; })}</div>
              <details className="report-original"><summary><span><BookOpen size={16} />完整原文與計算依據</span><ArrowDown size={16} /></summary><pre>{report.markdown}</pre></details><p className="report-time">生成於 {timestamp(report.created_at)} · Asia/Taipei</p>
            </> : <div className="empty-reading"><Moon size={35} strokeWidth={1} /><h3>這一頁，還留著空白。</h3><p>{date} 的{kindLabels[kind]}尚未生成。<br />先回顧一段已保存的星語吧。</p><button className="ink-button" onClick={() => setPanel('history')}>翻開時光手札 <ArrowUpRight size={16} /></button></div>)}
            {!loading && !error && panel === 'history' && <div className="journal-list">{data?.history.length ? data.history.map(item => <button key={item.kind + item.start} onClick={() => { setDate(item.start); openPanel('reading', item.kind); }}><span className="journal-icon"><History size={18} strokeWidth={1.3} /></span><span><strong>{kindLabels[item.kind]}</strong><small>{item.start}{item.start !== item.end ? ` — ${item.end}` : ''}</small></span><ChevronRight size={18} /></button>) : <div className="empty-reading"><BookOpen size={32} strokeWidth={1} /><h3>故事，從第一頁開始。</h3><p>目前尚無保存的運勢報告。</p></div>}</div>}
            {error && <button className="ink-button" onClick={() => setRefresh(value => value + 1)}>重新讀取 <RefreshCw size={15} /></button>}
            <div className="reader-bottom"><button className="text-button" onClick={() => openPanel(panel === 'history' ? 'reading' : 'history')}>{panel === 'history' ? <ArrowLeft size={14} /> : <History size={14} />}{panel === 'history' ? '回到閱讀' : '時光手札'}</button><details className="version-details"><summary>保存版本</summary><label><span>選擇保存版本</span><select aria-label="保存版本" value={revision} onChange={event => setRevision(event.target.value)}><option value="">最近生成</option>{data?.revisions.map(value => <option key={value} value={value}>{value.slice(0, 8)}</option>)}</select></label><p>依生成時間選用保存版本；不代表已依目前設定重新計算。</p></details></div>
          </>}
        </div>}
      </div>
    </dialog>
  </main>;
}
