'use client';
// Data display: TracedFigure, StatTile, SummaryTiles, CoverageBar, GroupedList, TransactionTable.
import * as React from 'react';
import { ChevronRight, Check, Landmark, Scale, Copy as CopyIcon } from 'lucide-react';
import { cx, formatBDT, formatDate, formatNumber, formatUnit, Lang, Masked, Provenance, useLang } from './util';
import { ProvenanceTag } from './core';
import type { EvidenceMap, TracedValue, Transaction } from '@/lib/data/types';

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
  const text = formatUnit(value, unit, l, signed);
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

// ---------------- SummaryTiles ----------------
export interface SummaryTilesProps {
  map: EvidenceMap;
  onOpen: (key: string, label: string, tv: TracedValue) => void;
  activeKey?: string | null;
  /** Extra tiles after the three summary ones. */
  children?: React.ReactNode;
}
/** Average weekly income, lean weeks and existing instalment from the evidence map; a missing figure shows "—" and why. */
export function SummaryTiles({ map, onOpen, activeKey, children }: SummaryTilesProps) {
  const l = useLang();
  const t = (en: string, bn: string) => (l === 'bn' ? bn : en);
  const { avgWeeklyIncome: avg, volatility: vol, leanWeeks: lean, obligations: ob } = map.summary;
  const needWeek = t('Needs one complete week of records', 'অন্তত একটি পূর্ণ সপ্তাহের তথ্য লাগবে');
  const tile = (key: string, label: string, figLabel: string, tv: TracedValue | null, caption: React.ReactNode) => (
    <StatTile label={label} caption={caption}
      figure={tv
        ? <TracedFigure value={tv.value} unit={tv.unit} provenance={tv.provenance} label={figLabel} size="xl" active={activeKey === key} onOpen={() => onOpen(key, figLabel, tv)} />
        : <span className="cl-fig--xl cl-muted">—</span>} />
  );
  return (
    <div className="cl-grid cl-grid--4">
      {tile('avg', t('Average weekly income', 'গড় সাপ্তাহিক আয়'), t('Average weekly income', 'গড় সাপ্তাহিক আয়'), avg,
        !avg ? needWeek : vol ? `${t('Volatility', 'ওঠানামা')} ${formatNumber(vol.value, l)}%` : t('Volatility needs two complete weeks', 'ওঠানামা বুঝতে দুটি পূর্ণ সপ্তাহ লাগবে'))}
      {tile('lean', t('Lean weeks', 'কম আয়ের সপ্তাহ'), t('Lean weeks', 'কম আয়ের সপ্তাহ'), lean,
        !lean ? needWeek : `${t('of', 'মোট')} ${formatNumber(map.weeksOfRecords, l)}${map.leanThreshold != null ? ` · ${t('below', 'এর নিচে')} ${formatBDT(map.leanThreshold, { lang: l })}` : ''}`)}
      {tile('obligations', t('Existing instalment', 'চলমান কিস্তি'), t('Observed lender payments, weekly', 'পর্যবেক্ষিত ঋণ পরিশোধ, সাপ্তাহিক'), ob,
        ob ? t('Weekly · observed lender payments', 'সাপ্তাহিক · পর্যবেক্ষিত ঋণ পরিশোধ') : t('None observed', 'কিছু পাওয়া যায়নি'))}
      {children}
    </div>
  );
}

// ---------------- CoverageBar ----------------
export interface CoverageBarProps {
  observed: number; declared: number; unknown?: number;
  from: string; to: string; weeks: number; lang?: Lang;
}
/** Share of weekly income that is observed / declared / unknown: a thin segmented bar with its legend. */
export function CoverageBar({ observed, declared, unknown = 0, from, to, weeks, lang }: CoverageBarProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const pct = (v: number) => `${Math.round(v * 100)}%`;
  const parts = [
    { k: 'observed', v: observed, label: 'Observed' },
    { k: 'declared', v: declared, label: 'Declared' },
    { k: 'unknown', v: unknown, label: 'Unknown' },
  ].filter((p) => p.v > 0);
  return (
    <div className="cl-coverage">
      <div className="cl-coverage__bar" role="img" aria-label={`Income coverage: ${parts.map((p) => `${p.label} ${pct(p.v)}`).join(', ')}`}>
        {parts.map((p) => <span key={p.k} className={`cl-coverage__seg is-${p.k}`} style={{ flexGrow: p.v }} />)}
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
/** The backend's fixed categories, as shown to officers. */
export const CATEGORY_LABEL: Record<string, { en: string; bn: string }> = {
  business_income: { en: 'Business income', bn: 'ব্যবসার আয়' },
  transfer_in: { en: 'Transfer in', bn: 'প্রাপ্ত ট্রান্সফার' },
  cash_in: { en: 'Cash in', bn: 'ক্যাশ ইন' },
  loan_disbursement: { en: 'Loan disbursement', bn: 'ঋণ প্রাপ্তি' },
  business_expense: { en: 'Business expense', bn: 'ব্যবসার খরচ' },
  household_expense: { en: 'Household expense', bn: 'সংসারের খরচ' },
  loan_repayment: { en: 'Loan repayment', bn: 'ঋণ পরিশোধ' },
  transfer_out: { en: 'Transfer out', bn: 'প্রেরিত ট্রান্সফার' },
  cash_out: { en: 'Cash out', bn: 'ক্যাশ আউট' },
  other: { en: 'Other', bn: 'অন্যান্য' },
};
export const categoryLabel = (key: string, lang: Lang) => CATEGORY_LABEL[key]?.[lang] ?? key;

export interface TransactionTableProps {
  rows: Transaction[];
  /** Called with the transaction when its amount is activated (opens the drawer on its statement row). */
  onOpen?: (t: Transaction) => void;
  activeId?: string;
  lang?: Lang;
}
const confLabel = (c: number) => (c >= 0.85 ? 'High' : c >= 0.7 ? 'Medium' : 'Low');
const CONF_BN = { High: 'উচ্চ', Medium: 'মধ্যম', Low: 'নিম্ন' };
const FLAG: Record<string, { label: string; bn: string; icon: React.ComponentType<any>; tone: string }> = {
  possible_lender_payment: { label: 'Possible lender payment', bn: 'সম্ভাব্য ঋণ পরিশোধ', icon: Landmark, tone: 'warning' },
  balance_inconsistency: { label: 'Balance inconsistency', bn: 'ব্যালেন্সে অমিল', icon: Scale, tone: 'critical' },
  possible_duplicate: { label: 'Possible duplicate of ledger entry', bn: 'খাতার এন্ট্রির সম্ভাব্য ডুপ্লিকেট', icon: CopyIcon, tone: 'info' },
};
export function TransactionTable({ rows, onOpen, activeId, lang }: TransactionTableProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const t = (en: string, bn: string) => (l === 'bn' ? bn : en);
  return (
    <div className="cl-table-wrap">
      <table className="cl-table">
        <thead>
          <tr>
            <th scope="col">{t('Date', 'তারিখ')}</th>
            <th scope="col">{t('Description', 'বিবরণ')}</th>
            <th scope="col" className="is-num">{t('Amount', 'পরিমাণ')}</th>
            <th scope="col">{t('Category · why', 'ধরন · কারণ')}</th>
            <th scope="col">{t('Source', 'উৎস')}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const flags = r.flags.filter((f) => f in FLAG);
            const last = r.corrections[r.corrections.length - 1];
            const conf = r.categoryConfidence == null ? null : confLabel(r.categoryConfidence);
            return (
              <tr key={r.id} className={cx(activeId === r.id && 'is-active')}>
                <td className="cl-nowrap cl-muted">{formatDate(r.date, { lang: l, short: true })}</td>
                <td>
                  <div className="cl-table__desc"><Masked value={r.description} kind="text" /></div>
                  {flags.length > 0 && (
                    <div className="cl-table__flags">
                      {flags.map((f) => { const F = FLAG[f]; const I = F.icon; return <span key={f} className={cx('cl-flag', `cl-flag--${F.tone}`)}><I size={12} strokeWidth={2} aria-hidden />{t(F.label, F.bn)}</span>; })}
                    </div>
                  )}
                </td>
                <td className="is-num">
                  <button type="button" className={cx('cl-amount', r.direction === 'in' ? 'is-in' : 'is-out')} onClick={() => onOpen?.(r)} aria-label={`${r.direction === 'in' ? t('Money in', 'টাকা এসেছে') : t('Money out', 'টাকা গেছে')} ${formatBDT(r.amount, { lang: l })}. ${t('Show statement row', 'স্টেটমেন্টের সারি দেখুন')}`}>
                    {formatBDT(r.direction === 'in' ? r.amount : -r.amount, { lang: l, sign: true, unit: false })}
                  </button>
                </td>
                <td>
                  <div className="cl-table__cat">
                    <span>{categoryLabel(r.category, l)}</span>
                    <span className={cx('cl-conf', conf && `cl-conf--${conf.toLowerCase()}`)}>
                      {conf ? `${l === 'bn' ? CONF_BN[conf] : conf} · ${r.categoryConfidence!.toFixed(2)}` : '—'}
                    </span>
                  </div>
                  <div className="cl-table__reason">
                    {last
                      ? t(`Corrected by officer from ${categoryLabel(last.from, l)} to ${categoryLabel(last.to, l)}`, `কর্মকর্তা ${categoryLabel(last.from, l)} থেকে ${categoryLabel(last.to, l)}-এ সংশোধন করেছেন`)
                      : r.categoryReason}
                  </div>
                </td>
                <td><ProvenanceTag kind={r.provenance} source={r.provenance === 'observed' ? t('statement', 'স্টেটমেন্ট') : t('confirm', 'যাচাই করুন')} corrected={r.corrections.length > 0} /></td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
