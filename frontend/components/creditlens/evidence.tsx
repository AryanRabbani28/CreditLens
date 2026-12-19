'use client';
// Evidence: StatementPageViewer, LedgerPhotoViewer, EvidenceDrawer, ReconcileMatch.
import * as React from 'react';
import { ChevronUp, ChevronDown, RotateCw, X, FileText, NotebookPen, UserRound, Cpu, Pencil, Check, ArrowLeftRight, Undo2, Landmark } from 'lucide-react';
import { cx, formatBDT, formatDate, formatUnit, Lang, mask, Masked, Provenance, usePrivacy, useLang } from './util';
import { Button, ProvenanceTag, SegmentedControl } from './core';
import { Banner } from './feedback';
import { statementPage as syntheticPage, type StatementRow } from './fixtures';
import { useLedger, useStatementPage } from '@/lib/data/hooks';
import { dataSource } from '@/lib/data/source';
import type { Declaration, LedgerEntry, ReconCandidate, SourceRef, TracedValue } from '@/lib/data/types';

/** What the viewer draws; the Reconcile screen still passes fixture entries until its slice lands. */
export type ViewerEntry = Pick<LedgerEntry, 'id' | 'n' | 'date' | 'amount' | 'type' | 'marker'> & { note?: string | null };

const pct = (v: number, of: number) => `${(v / of) * 100}%`;

// ---------------- StatementPageViewer ----------------
export interface StatementPageData {
  documentId: string; page: number; widthPt: number; heightPt: number;
  piiBoxes: [number, number, number, number][];
  /** Only the synthetic drawing needs these; without an image they come from the fixture page. */
  holder?: string; wallet?: string; period?: string; opening?: number; rows?: StatementRow[];
}
export interface StatementPageViewerProps {
  page: StatementPageData;
  /** Row indexes into `page.rows` to box, numbered 1, 2, 3 in this order (matches the drawer's source list). */
  highlights?: number[];
  /** Boxes in PDF points (x0, top, x1, bottom) to draw instead of the `highlights` rows. */
  boxes?: [number, number, number, number][];
  /** Height of the scrollable stage in px. */
  height?: number;
  /** Server-rendered page image. When absent the synthetic page is drawn from `page.rows`. */
  imageUrl?: string;
}
/** A statement page with the contributing rows boxed. Boxes are positioned in percentages of the page, so they stay aligned at any zoom. */
export function StatementPageViewer({ page, highlights = [], boxes, height = 420, imageUrl }: StatementPageViewerProps) {
  const { enabled: privacy } = usePrivacy();
  const [zoom, setZoom] = React.useState<'fit' | '100' | '200'>('fit');
  const [active, setActive] = React.useState(0);
  const stage = React.useRef<HTMLDivElement>(null);
  const boxEls = React.useRef<Array<HTMLDivElement | null>>([]);
  const drawn = { ...syntheticPage, ...page };
  const rects = boxes ?? highlights.map((ri) => drawn.rows[ri].bbox);
  const scale = zoom === 'fit' ? null : zoom === '100' ? 1.333 : 2.666; // 1pt = 1.333px at 96dpi
  React.useEffect(() => {
    const el = boxEls.current[active];
    const st = stage.current;
    if (el && st) st.scrollTo({ top: el.offsetTop - st.clientHeight / 3, left: zoom === 'fit' ? 0 : el.offsetLeft - 24, behavior: 'smooth' });
  }, [active, zoom]);
  const n = rects.length;
  return (
    <div className="cl-viewer">
      <div className="cl-viewer__bar">
        <SegmentedControl size="sm" label="Zoom" value={zoom} onChange={setZoom}
          options={[{ value: 'fit', label: 'Fit width' }, { value: '100', label: '100%' }, { value: '200', label: '200%' }]} />
        <div className="cl-viewer__nav">
          <span className="cl-viewer__count">Row {Math.min(active + 1, n)} of {n}</span>
          <Button size="sm" variant="gray" icon={ChevronUp} aria-label="Previous highlight" disabled={active === 0} onClick={() => setActive((a) => a - 1)} />
          <Button size="sm" variant="gray" icon={ChevronDown} aria-label="Next highlight" disabled={active >= n - 1} onClick={() => setActive((a) => a + 1)} />
        </div>
      </div>
      <div className="cl-viewer__stage" ref={stage} style={{ height }}>
        <div className="cl-page" style={{ width: scale ? page.widthPt * scale : '100%', aspectRatio: `${page.widthPt} / ${page.heightPt}` }}>
          {imageUrl ? <img src={imageUrl} alt={`Statement page ${page.page}`} /> : <SyntheticStatement page={drawn} />}
          {rects.map(([x0, top, x1, bottom], i) => {
            return (
              <div key={i} ref={(el) => { boxEls.current[i] = el; }} className={cx('cl-hl', i === active && 'is-active')}
                style={{ left: pct(x0, page.widthPt), top: pct(top, page.heightPt), width: pct(x1 - x0, page.widthPt), height: pct(bottom - top, page.heightPt) }}>
                <span className="cl-hl__n">{i + 1}</span>
              </div>
            );
          })}
          {privacy && page.piiBoxes.map(([x0, top, x1, bottom], i) => (
            <div key={'r' + i} className="cl-redact" aria-label="Redacted" style={{ left: pct(x0, page.widthPt), top: pct(top, page.heightPt), width: pct(x1 - x0, page.widthPt), height: pct(bottom - top, page.heightPt) }} />
          ))}
        </div>
      </div>
    </div>
  );
}

/** Draws the synthetic statement in PDF points so the row boxes line up exactly. Always labelled synthetic. */
export function SyntheticStatement({ page }: { page: Required<StatementPageData> }) {
  const money = (v?: number) => (v == null ? '' : v.toLocaleString('en-IN'));
  const { enabled } = usePrivacy(); // SVG <text> can't hold <Masked>, so mask the strings
  const pii = (v: string, kind: 'name' | 'phone') => (enabled ? mask(v, kind) : v);
  return (
    <svg viewBox={`0 0 ${page.widthPt} ${page.heightPt}`} className="cl-statement" role="img" aria-label="Synthetic mobile wallet statement page">
      <rect width={page.widthPt} height={page.heightPt} fill="#ffffff" />
      <text x="297" y="520" textAnchor="middle" transform="rotate(-30 297 520)" className="st-water">SYNTHETIC</text>
      <rect x="36" y="36" width="523" height="44" rx="4" fill="#eef1f2" />
      <text x="48" y="63" className="st-title">Mobile wallet statement</text>
      <rect x="430" y="48" width="117" height="20" rx="10" fill="none" stroke="#132b3a" strokeWidth="1" />
      <text x="488.5" y="62" textAnchor="middle" className="st-tag">SYNTHETIC · DEMO</text>
      {[['Account holder', pii(page.holder, 'name'), 116], ['Wallet number', pii(page.wallet, 'phone'), 136], ['Statement period', page.period, 156], ['Opening balance', `BDT ${money(page.opening)}`, 176]].map(([k, v, y]) => (
        <g key={k as string}><text x="40" y={y as number} className="st-k">{k}</text><text x="122" y={y as number} className="st-v">{v}</text></g>
      ))}
      <rect x="36" y="188" width="523" height="22" fill="#eef1f2" />
      {[['Date', 40, 'start'], ['TrxID', 96, 'start'], ['Description', 168, 'start'], ['Debit', 430, 'end'], ['Credit', 495, 'end'], ['Balance', 555, 'end']].map(([t, x, a]) => (
        <text key={t as string} x={x as number} y="203" textAnchor={a as any} className="st-h">{t}</text>
      ))}
      {page.rows.map((r, i) => {
        const y = r.bbox[1] + 15;
        return (
          <g key={i}>
            <line x1="36" x2="559" y1={r.bbox[3] + 1} y2={r.bbox[3] + 1} stroke="#e3e8ea" strokeWidth="0.75" />
            <text x="40" y={y} className="st-c">{r.date}</text>
            <text x="96" y={y} className="st-c st-mono">{r.trx}</text>
            <text x="168" y={y} className="st-c">{r.desc}</text>
            {r.pii && <text x="266" y={y} className="st-c">{pii(r.pii, 'phone')}</text>}
            <text x="430" y={y} textAnchor="end" className="st-c">{money(r.debit)}</text>
            <text x="495" y={y} textAnchor="end" className="st-c">{money(r.credit)}</text>
            <text x="555" y={y} textAnchor="end" className="st-c">{money(r.balance)}</text>
          </g>
        );
      })}
      <text x="297" y="806" textAnchor="middle" className="st-k">Page 1 of 1 · Generated for the CreditLens demo · not a real statement</text>
    </svg>
  );
}

// ---------------- LedgerPhotoViewer ----------------
export interface LedgerPhotoViewerProps {
  entries: ViewerEntry[];
  activeId?: string;
  onSelect?: (e: ViewerEntry) => void;
  /** The team's real photo. When absent, a drawn placeholder is shown and labelled AI-generated. */
  photoUrl?: string;
  height?: number;
  lang?: Lang;
}
/** The halkhata photo with numbered markers at normalised (0–1) coordinates. Entries stay Declared. */
export function LedgerPhotoViewer({ entries, activeId, onSelect, photoUrl, height = 420, lang }: LedgerPhotoViewerProps) {
  const [rot, setRot] = React.useState(0);
  const [zoom, setZoom] = React.useState<'fit' | '200'>('fit');
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  // an uploaded page can show names and phone numbers we cannot box, so privacy mode hides the whole photo
  const { enabled: privacy } = usePrivacy();
  return (
    <div className="cl-viewer">
      <div className="cl-viewer__bar">
        <SegmentedControl size="sm" label="Zoom" value={zoom} onChange={setZoom} options={[{ value: 'fit', label: 'Fit' }, { value: '200', label: '200%' }]} />
        <Button size="sm" variant="gray" icon={RotateCw} onClick={() => setRot((r) => (r + 90) % 360)}>Rotate</Button>
      </div>
      <div className="cl-viewer__stage is-dark" style={{ height }}>
        <div className="cl-photo" style={{ width: zoom === 'fit' ? 'min(100%, ' + (height - 24) * 0.75 + 'px)' : 600 * 1.2, transform: `rotate(${rot}deg)` }}>
          {photoUrl ? <img src={photoUrl} alt="Photographed ledger page" className={privacy ? 'is-private' : undefined} /> : <LedgerPlaceholder entries={entries} />}
          {photoUrl && privacy && <span className="cl-photo__label">{l === 'bn' ? 'গোপনীয়তা মোডে ছবি লুকানো' : 'Photo hidden in privacy mode'}</span>}
          {entries.map((e) => (
            <button key={e.id} type="button" className={cx('cl-marker', e.id === activeId && 'is-active')}
              style={{ left: `${e.marker.x * 100}%`, top: `${e.marker.y * 100}%` }} onClick={() => onSelect?.(e)}
              aria-label={`Entry ${e.n}: ${formatBDT(e.amount)} on ${formatDate(e.date)}`}>{e.n}</button>
          ))}
          {!photoUrl && <span className="cl-photo__label">AI-generated placeholder · use your team’s photo</span>}
        </div>
      </div>
      <div className="cl-viewer__caption">
        <ProvenanceTag kind="declared" source={l === 'bn' ? 'কাগজের খাতা' : 'paper ledger'} lang={l} />
        <span>{l === 'bn' ? 'ছবি দেখায় কী লেখা আছে, তা সত্য কিনা নয়।' : 'A photo shows what was written, not that it is true.'}</span>
      </div>
    </div>
  );
}

const bnDigits = (s: string) => s.replace(/\d/g, (d) => '০১২৩৪৫৬৭৮৯'[+d]);
/** Drawn stand-in for a photographed halkhata page (no real ledger). */
export function LedgerPlaceholder({ entries }: { entries: ViewerEntry[] }) {
  return (
    <svg viewBox="0 0 600 800" className="cl-ledger" role="img" aria-label="Placeholder drawing of a paper ledger page">
      <rect width="600" height="800" fill="#3a3129" />
      <g transform="rotate(-1.2 300 400)">
        <rect x="56" y="36" width="492" height="732" rx="6" fill="#f5efe0" />
        {Array.from({ length: 17 }, (_, i) => <line key={i} x1="56" x2="548" y1={124 + i * 40} y2={124 + i * 40} stroke="#9fb6d1" strokeWidth="1" />)}
        <line x1="168" x2="168" y1="36" y2="768" stroke="#d07a7a" strokeWidth="1.5" />
        <line x1="420" x2="420" y1="36" y2="768" stroke="#d07a7a" strokeWidth="1" />
        <text x="300" y="92" textAnchor="middle" className="lg-head">হালখাতা — ডিসেম্বর ২০২৬</text>
        <text x="96" y="116" className="lg-col">তারিখ</text><text x="182" y="116" className="lg-col">বিবরণ</text><text x="530" y="116" textAnchor="end" className="lg-col">টাকা</text>
        {entries.map((e) => {
          const y = e.marker.y * 800 + 8;
          const [, m, d] = e.date.split('-');
          return (
            <g key={e.id}>
              <text x="98" y={y} className="lg-ink">{bnDigits(`${+d}/${+m}`)}</text>
              <text x="182" y={y} className="lg-ink">{e.note}</text>
              <text x="530" y={y} textAnchor="end" className="lg-ink">{(e.type === 'expense' ? '−' : '') + bnDigits(e.amount.toLocaleString('en-IN'))}</text>
            </g>
          );
        })}
      </g>
    </svg>
  );
}

// ---------------- EvidenceDrawer ----------------
export type EvidenceSourceKind = 'statement_row' | 'ledger_entry' | 'declaration' | 'policy' | 'model' | 'correction';
export interface EvidenceSource { id: string; kind: EvidenceSourceKind; title: string; meta: string; amount?: number; n?: number }
export interface EvidenceDrawerProps {
  open?: boolean;
  onClose?: () => void;
  label: string;
  value: number;
  /** Unit of `value`; BDT unless the figure is weeks, percent or a count. */
  unit?: TracedValue['unit'];
  provenance: Provenance;
  provenanceSource?: string;
  sources: EvidenceSource[];
  /** The viewer for the selected source (StatementPageViewer or LedgerPhotoViewer). */
  children?: React.ReactNode;
  /** Render in the document flow (previews, the static mockup's split view) instead of as a fixed side sheet. */
  inline?: boolean;
  height?: number;
}
const SRC_ICON: Record<EvidenceSourceKind, React.ComponentType<any>> = { statement_row: FileText, ledger_entry: NotebookPen, declaration: UserRound, policy: Landmark, model: Cpu, correction: Pencil };
const SRC_GROUP: Record<EvidenceSourceKind, string> = { statement_row: 'Statement rows', ledger_entry: 'Ledger entries', declaration: 'Declarations', policy: 'Lender policy', model: 'Model output', correction: 'Corrections' };
/** Side sheet listing every source behind a figure, grouped by kind, with the viewer for the selected one. */
export function EvidenceDrawer({ open = true, onClose, label, value, unit = 'BDT', provenance, provenanceSource, sources, children, inline, height }: EvidenceDrawerProps) {
  const close = React.useRef<HTMLButtonElement>(null);
  React.useEffect(() => {
    if (!open || inline) return;
    close.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose?.();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, inline, onClose]);
  if (!open) return null;
  const groups = (Object.keys(SRC_GROUP) as EvidenceSourceKind[]).map((k) => ({ k, items: sources.filter((s) => s.kind === k) })).filter((g) => g.items.length);
  return (
    <aside className={cx('cl-drawer', inline && 'is-inline')} role={inline ? 'region' : 'dialog'} aria-modal={inline ? undefined : true} aria-label={`Evidence for ${label}`} style={height ? { height } : undefined}>
      <header className="cl-drawer__head">
        <div>
          <div className="cl-drawer__label">{label}</div>
          <div className="cl-drawer__value">{formatUnit(value, unit)}</div>
          <ProvenanceTag kind={provenance} source={provenanceSource} />
        </div>
        <button ref={close} type="button" className="cl-close" onClick={onClose} aria-label="Close evidence"><X size={16} strokeWidth={2.4} /></button>
      </header>
      <div className="cl-drawer__body">
        {groups.map((g) => (
          <section key={g.k} className="cl-drawer__group">
            <h3 className="cl-section-label">{SRC_GROUP[g.k]} · {g.items.length}</h3>
            <ol className="cl-srclist">
              {g.items.map((s) => {
                const I = SRC_ICON[s.kind];
                return (
                  <li key={s.id} className="cl-src">
                    <span className="cl-src__n">{s.n ?? <I size={14} strokeWidth={1.9} />}</span>
                    <span className="cl-src__text"><span className="cl-src__title"><Masked value={s.title} kind="text" /></span><span className="cl-src__meta">{s.meta}</span></span>
                    {s.amount != null && <span className="cl-src__amt">{formatBDT(s.amount, { sign: true })}</span>}
                  </li>
                );
              })}
            </ol>
          </section>
        ))}
        {children && <div className="cl-drawer__viewer">{children}</div>}
      </div>
    </aside>
  );
}

const DECL_KIND: Record<Declaration['kind'], string> = {
  household_expense: 'Household expenses',
  business_expense: 'Business expenses',
  obligation: 'Existing loan',
  other_income: 'Other household income',
};
/** One drawer source per ref. `idPrefix` keeps ids unique when several figures share a screen. */
export function refsToSources(refs: SourceRef[], idPrefix: string, declarations: Declaration[]): EvidenceSource[] {
  return refs.map((r, i): EvidenceSource => {
    const id = `${idPrefix}-${i}`;
    switch (r.kind) {
      case 'statement_row':
        return { id, kind: 'statement_row', title: 'bKash statement row', meta: `Statement p.${r.page} · row ${r.rowIndex + 1}` };
      case 'declaration': {
        const d = declarations.find((x) => x.id === r.declarationId);
        const kind = d && (d.kind === 'obligation' && d.lender ? `Existing loan (${d.lender})` : DECL_KIND[d.kind]);
        return {
          id, kind: 'declaration',
          title: d ? `${kind}, ${formatBDT(d.amount)} ${d.frequency}` : 'Declaration',
          meta: `Declared by ${r.declaredBy} · ${formatDate(r.declaredAt)}`,
        };
      }
      case 'model':
        return { id, kind: 'model', title: `${r.modelId} ${r.version}${r.quantile ? ' · ' + r.quantile.toUpperCase() : ''}`, meta: r.assumptions.join('; ') };
      default:
        return { id, kind: 'ledger_entry', title: 'Ledger entry', meta: 'Declared in the paper ledger' };
    }
  });
}

/**
 * The statement page behind a figure: the page of the first statement-row ref, with that page's rows boxed.
 * Privacy mode asks for the masked image; with it off the raw page is shown. Several pages get a switcher.
 */
export function EvidenceStatement({ refs, height = 460 }: { refs: SourceRef[]; height?: number }) {
  const { enabled: privacy } = usePrivacy();
  const lang = useLang();
  const rows = refs.filter((r) => r.kind === 'statement_row');
  const pages = [...new Set(rows.map((r) => `${r.documentId}#${r.page}`))];
  const [chosen, setChosen] = React.useState(pages[0]);
  const key = pages.includes(chosen) ? chosen : pages[0];
  const cur = rows.find((r) => `${r.documentId}#${r.page}` === key);
  const q = useStatementPage(cur?.documentId, cur?.page);
  if (!cur) return null;
  const mine = rows.filter((r) => `${r.documentId}#${r.page}` === key);
  return (
    <>
      {pages.length > 1 && (
        <SegmentedControl size="sm" label={lang === 'bn' ? 'পৃষ্ঠা' : 'Page'} value={key} onChange={setChosen}
          options={pages.map((p) => ({ value: p, label: `p.${p.split('#')[1]}` }))} />
      )}
      {q.isPending ? <span className="cl-skeleton" role="status" aria-busy="true" />
        : q.error ? <Banner tone="critical" title={lang === 'bn' ? 'পৃষ্ঠা লোড করা যায়নি' : "Couldn't load the statement page"}>{q.error.message}</Banner>
        : <StatementPageViewer key={key} page={q.data} boxes={mine.map((r) => r.bbox)} imageUrl={dataSource.pageImageUrl(q.data, privacy)} height={height} />}
    </>
  );
}

/** The halkhata photo behind a figure: the photo of the first ledger-entry ref, with that entry's marker active. */
export function EvidenceLedger({ borrowerId, refs, height = 460 }: { borrowerId: string; refs: SourceRef[]; height?: number }) {
  const lang = useLang();
  const q = useLedger(borrowerId);
  const first = refs.find((r) => r.kind === 'ledger_entry');
  if (!first) return null;
  if (q.isPending) return <span className="cl-skeleton" role="status" aria-busy="true" />;
  if (q.error) return <Banner tone="critical" title={lang === 'bn' ? 'খাতার ছবি লোড করা যায়নি' : "Couldn't load the ledger photo"}>{q.error.message}</Banner>;
  const photo = q.data.photos.find((p) => p.id === first.photoId);
  return <LedgerPhotoViewer entries={q.data.entries.filter((e) => e.photoId === first.photoId)} activeId={first.entryId} photoUrl={photo?.url} height={height} />;
}

// ---------------- ReconcileMatch ----------------
export interface ReconcileMatchProps {
  match: ReconCandidate;
  /** Skip is the officer's "decide later"; it is not stored. */
  skipped?: boolean;
  busy?: boolean;
  onDecide?: (a: 'confirm' | 'reject' | 'skip') => void;
  onUndo?: () => void;
  onOpenRow?: () => void;
  onOpenPhoto?: () => void;
}
/** One candidate match between a ledger entry and a digital record. Nothing is auto-merged: the officer decides. */
export function ReconcileMatch({ match, skipped, busy, onDecide, onUndo, onOpenRow, onOpenPhoto }: ReconcileMatchProps) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const st = match.status === 'pending' && skipped ? 'skipped' : match.status;
  const amount = formatBDT(match.ledger.amount, { lang });
  return (
    <article className={cx('cl-match', `is-${st}`)}>
      <header className="cl-match__head">
        <h3 className="cl-match__title">{t('Possible duplicate', 'সম্ভাব্য ডুপ্লিকেট')}</h3>
        <span className="cl-score" title={t('Ranks candidates by amount, date, direction and note clues. Not a probability.', 'পরিমাণ, তারিখ, দিক ও নোট দেখে সাজানো। এটি সম্ভাবনা নয়।')}>{t('Match', 'মিল')} {match.score.toFixed(2)}</span>
      </header>
      <div className="cl-match__pair">
        <div className="cl-match__side">
          <ProvenanceTag kind="observed" source={t('statement', 'স্টেটমেন্ট')} lang={lang} />
          <div className="cl-match__amt">{formatBDT(match.digital.amount, { lang })}</div>
          <div className="cl-match__meta">{formatDate(match.digital.date, { lang })} · <Masked value={match.digital.description} kind="text" /></div>
          <button type="button" className="cl-link" onClick={onOpenRow}>{t(`Open statement row ${match.digital.source.rowIndex + 1}`, `স্টেটমেন্টের সারি ${match.digital.source.rowIndex + 1} খুলুন`)}</button>
        </div>
        <span className="cl-match__swap" aria-hidden><ArrowLeftRight size={16} strokeWidth={1.9} /></span>
        <div className="cl-match__side">
          <ProvenanceTag kind="declared" source={t('ledger', 'খাতা')} lang={lang} />
          <div className="cl-match__amt">{amount}</div>
          <div className="cl-match__meta">{formatDate(match.ledger.date, { lang })}{match.ledger.note && <> · <span className="cl-bn">{match.ledger.note}</span></>}</div>
          <button type="button" className="cl-link" onClick={onOpenPhoto}>{t(`Open photo, entry ${match.ledger.n}`, `ছবি খুলুন, এন্ট্রি ${match.ledger.n}`)}</button>
        </div>
      </div>
      <ul className="cl-match__why">
        {match.reasons.map((r) => <li key={r.en}><Check size={14} strokeWidth={2.4} aria-hidden />{lang === 'bn' ? r.bn : r.en}</li>)}
      </ul>
      {st === 'pending' ? (
        <footer className="cl-match__actions">
          <Button variant="filled" disabled={busy} onClick={() => onDecide?.('confirm')}>{t('Confirm duplicate', 'ডুপ্লিকেট নিশ্চিত করুন')}</Button>
          <Button variant="gray" disabled={busy} onClick={() => onDecide?.('reject')}>{t('Not a duplicate', 'ডুপ্লিকেট নয়')}</Button>
          <Button variant="plain" disabled={busy} onClick={() => onDecide?.('skip')}>{t('Skip', 'পরে দেখব')}</Button>
        </footer>
      ) : (
        <footer className="cl-match__done" role="status">
          <span>
            {st === 'confirmed' ? t(`Confirmed duplicate · ${amount} counted once`, `ডুপ্লিকেট নিশ্চিত · ${amount} একবার গোনা হয়েছে`)
              : st === 'rejected' ? t('Marked not a duplicate · both entries counted', 'ডুপ্লিকেট নয় · দুটোই গোনা হয়েছে')
              : t('Skipped · decide later', 'বাদ রাখা হয়েছে · পরে ঠিক করুন')}
            {match.decidedAt && st !== 'skipped' && ` · ${match.decidedBy} · ${formatDate(match.decidedAt, { lang })}`}
          </span>
          <Button size="sm" variant="plain" icon={Undo2} disabled={busy} onClick={onUndo}>{t('Undo', 'ফিরিয়ে নিন')}</Button>
        </footer>
      )}
    </article>
  );
}

export { mask };
