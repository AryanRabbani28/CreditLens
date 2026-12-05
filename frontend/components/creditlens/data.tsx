'use client';
// Data display: TracedFigure, StatTile, CoverageBar, GroupedList, TransactionTable.
import * as React from 'react';
import { ChevronRight, Check, Landmark, Scale, Copy as CopyIcon } from 'lucide-react';
import { cx, formatBDT, formatDate, formatNumber, Lang, Masked, Provenance, useLang } from './util';
import { ProvenanceTag } from './core';
import type { Txn } from './fixtures';

// ---------------- TracedFigure ----------------
export interface TracedFigureProps {
  value: number;
  unit?: 'BDT' | 'weeks' | 'percent' | 'count';
  provenance: Provenance;
  /** What the number is, read by screen readers and shown in the drawer: "Reconciled weekly income". */
  label: string;
  /** Opens the evidence drawer. Every data figure must have one. */
  onOpen?: () => void;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  lang?: Lang;
  signed?: boolean;
  corrected?: boolean;
  /** Marks the figure that the drawer is currently showing. */
  active?: boolean;
}
/** Every number that comes from data renders through this: value + provenance glyph + underline; click opens its evidence. */
export function TracedFigure({ value, unit = 'BDT', provenance, label, onOpen, size = 'md', lang, signed, corrected, active }: TracedFigureProps) {
  const ctx = useLang();
  const l = lang ?? ctx;
  const text = unit === 'BDT' ? formatBDT(value, { lang: l, sign: signed }) : unit === 'percent' ? `${formatNumber(value, l)}%` : unit === 'weeks' ? `${formatNumber(value, l)} ${l === 'bn' ? 'সপ্তাহ' : value === 1 ? 'week' : 'weeks'}` : formatNumber(value, l);
  return (
    <button type="button" className={cx('cl-fig', `cl-fig--${size}`, `cl-fig--${provenance}`, active && 'is-active')} onClick={onOpen}
      aria-label={`${label}: ${text}, ${provenance}${corrected ? ', corrected by officer' : ''}. Show evidence`}>
      <span className="cl-fig__value">{text}</span>
      <span className="cl-fig__glyph" aria-hidden />
    </button>
  );
}

// ---------------- StatTile ----------------
export interface StatTileProps {
  label: string;
  /** Usually a <TracedFigure size="xl" />. */
  figure: React.ReactNode;
  caption?: React.ReactNode;
  provenance?: Provenance;
  tone?: 'default' | 'tint';
}
export function StatTile({ label, figure, caption, provenance, tone = 'default' }: StatTileProps) {
  return (
    <div className={cx('cl-stat', tone === 'tint' && 'cl-stat--tint')}>
      <div className="cl-stat__label">{label}</div>
      <div className="cl-stat__figure">{figure}</div>
      {(caption || provenance) && (
        <div className="cl-stat__foot">
          {provenance && <ProvenanceTag kind={provenance} compact />}
          {caption && <span>{caption}</span>}
        </div>
      )}
    </div>
  );
}

// ---------------- CoverageBar ----------------
export interface CoverageBarProps {
  observed: number; declared: number; unknown: number;
  from: string; to: string; weeks: number; lang?: Lang;
}
/** Share of weekly income that is observed / declared / unknown: a thin segmented bar with its legend. */
export function CoverageBar({ observed, declared, unknown, from, to, weeks, lang }: CoverageBarProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const pct = (v: number) => `${Math.round(v * 100)}%`;
  const parts = [
    { k: 'observed', v: observed, label: 'Observed' },
    { k: 'declared', v: declared, label: 'Declared' },
    { k: 'unknown', v: unknown, label: 'Unknown' },
  ];
  return (
    <div className="cl-coverage">
      <div className="cl-coverage__bar" role="img" aria-label={`Income coverage: ${parts.map((p) => `${p.label} ${pct(p.v)}`).join(', ')}`}>
        {parts.map((p) => p.v > 0 && <span key={p.k} className={`cl-coverage__seg is-${p.k}`} style={{ flexGrow: p.v }} />)}
      </div>
      <div className="cl-coverage__legend">
        {parts.map((p) => (
          <span key={p.k} className="cl-coverage__key"><i className={`is-${p.k}`} />{p.label} <b>{pct(p.v)}</b></span>
        ))}
        <span className="cl-coverage__range">{formatDate(from, { lang: l, short: true })} – {formatDate(to, { lang: l })} · {weeks} weeks of records</span>
      </div>
    </div>
  );
}

// ---------------- GroupedList ----------------
export interface ListRow {
  id: string;
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  /** Leading element: an icon, avatar or checkbox. */
  leading?: React.ReactNode;
  /** Trailing value or element. */
  value?: React.ReactNode;
  accessory?: 'chevron' | 'check' | 'none';
  selected?: boolean;
  onClick?: () => void;
}
export interface ListSection { id: string; header?: React.ReactNode; footer?: React.ReactNode; rows: ListRow[] }
export interface GroupedListProps { sections: ListSection[]; /** Inset (cards) or plain (edge to edge inside a card). */ variant?: 'inset' | 'plain' }
/** Apple inset grouped list. Use for settings, assumptions, field pickers, access logs, sidebar-free navigation on phones. */
export function GroupedList({ sections, variant = 'inset' }: GroupedListProps) {
  return (
    <div className={cx('cl-glist', `cl-glist--${variant}`)}>
      {sections.map((s) => (
        <section key={s.id} className="cl-glist__section">
          {s.header && <h3 className="cl-glist__header">{s.header}</h3>}
          <ul className="cl-glist__rows">
            {s.rows.map((r) => {
              const Tag: any = r.onClick ? 'button' : 'div';
              return (
                <li key={r.id}>
                  <Tag type={r.onClick ? 'button' : undefined} className={cx('cl-glist__row', r.onClick && 'is-action', r.selected && 'is-selected')} onClick={r.onClick}
                    aria-pressed={r.accessory === 'check' && r.onClick ? !!r.selected : undefined}>
                    {r.leading && <span className="cl-glist__lead">{r.leading}</span>}
                    <span className="cl-glist__text">
                      <span className="cl-glist__title">{r.title}</span>
                      {r.subtitle && <span className="cl-glist__sub">{r.subtitle}</span>}
                    </span>
                    {r.value != null && <span className="cl-glist__value">{r.value}</span>}
                    {r.accessory === 'chevron' && <ChevronRight className="cl-glist__acc" size={16} strokeWidth={2} aria-hidden />}
                    {r.accessory === 'check' && (
                      <span className={cx('cl-glist__check', r.selected && 'is-on')} aria-hidden>{r.selected && <Check size={14} strokeWidth={2.6} />}</span>
                    )}
                  </Tag>
                </li>
              );
            })}
          </ul>
          {s.footer && <p className="cl-glist__footer">{s.footer}</p>}
        </section>
      ))}
    </div>
  );
}

// ---------------- TransactionTable ----------------
export interface TransactionTableProps {
  rows: Txn[];
  /** Called with the transaction when its row or amount is activated (opens the drawer on its statement row). */
  onOpen?: (t: Txn) => void;
  activeId?: string;
  lang?: Lang;
}
const confLabel = (c: number) => (c >= 0.85 ? 'High' : c >= 0.7 ? 'Medium' : 'Low');
const FLAG: Record<string, { label: string; icon: React.ComponentType<any>; tone: string }> = {
  possible_lender_payment: { label: 'Possible lender payment', icon: Landmark, tone: 'warning' },
  balance_inconsistency: { label: 'Balance inconsistency', icon: Scale, tone: 'critical' },
  possible_duplicate: { label: 'Possible duplicate of ledger entry', icon: CopyIcon, tone: 'info' },
};
export function TransactionTable({ rows, onOpen, activeId, lang }: TransactionTableProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  return (
    <div className="cl-table-wrap">
      <table className="cl-table">
        <thead>
          <tr>
            <th scope="col">Date</th>
            <th scope="col">Description</th>
            <th scope="col" className="is-num">Amount</th>
            <th scope="col">Category · why</th>
            <th scope="col">Source</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => (
            <tr key={t.id} className={cx(activeId === t.id && 'is-active')}>
              <td className="cl-nowrap cl-muted">{formatDate(t.date, { lang: l, short: true })}</td>
              <td>
                <div className="cl-table__desc"><Masked value={t.description} kind="text" /></div>
                {t.flags.length > 0 && (
                  <div className="cl-table__flags">
                    {t.flags.map((f) => { const F = FLAG[f]; const I = F.icon; return <span key={f} className={cx('cl-flag', `cl-flag--${F.tone}`)}><I size={12} strokeWidth={2} aria-hidden />{F.label}</span>; })}
                  </div>
                )}
              </td>
              <td className="is-num">
                <button type="button" className={cx('cl-amount', t.direction === 'in' ? 'is-in' : 'is-out')} onClick={() => onOpen?.(t)} aria-label={`${t.direction === 'in' ? 'Money in' : 'Money out'} ${formatBDT(t.amount)}. Show statement row`}>
                  {formatBDT(t.direction === 'in' ? t.amount : -t.amount, { lang: l, sign: true, unit: false })}
                </button>
              </td>
              <td>
                <div className="cl-table__cat">
                  <span>{t.category}</span>
                  <span className={cx('cl-conf', `cl-conf--${confLabel(t.confidence).toLowerCase()}`)}>{confLabel(t.confidence)} · {t.confidence.toFixed(2)}</span>
                </div>
                <div className="cl-table__reason">{t.correction ? `Corrected by officer from ${t.correction.from} to ${t.correction.to}` : t.reason}</div>
              </td>
              <td><ProvenanceTag kind={t.provenance} source={t.provenance === 'observed' ? 'statement' : 'confirm'} corrected={!!t.correction} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
