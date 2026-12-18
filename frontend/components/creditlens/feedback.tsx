'use client';
// Feedback: Banner, AlertCard, ChangeSummary, EmptyState.
import * as React from 'react';
import type { LucideIcon } from 'lucide-react';
import { Info, TriangleAlert, Clock, CircleCheck, CircleAlert, ChevronDown, FileText, ArrowRight, TrendingDown } from 'lucide-react';
import { cx, formatDate, useLang } from './util';
import { Button } from './core';

// ---------------- Banner ----------------
export interface BannerProps {
  tone?: 'info' | 'warning' | 'critical' | 'positive' | 'neutral';
  title: React.ReactNode;
  children?: React.ReactNode;
  action?: React.ReactNode;
  icon?: LucideIcon;
}
const BANNER_ICON = { info: Info, warning: Clock, critical: CircleAlert, positive: CircleCheck, neutral: Info };
/** Inline status message inside a page: stale records, insufficient evidence, no feasible schedule, saved. */
export function Banner({ tone = 'info', title, children, action, icon }: BannerProps) {
  const I = icon ?? BANNER_ICON[tone];
  return (
    <div className={cx('cl-banner', `cl-banner--${tone}`)} role={tone === 'critical' ? 'alert' : 'status'}>
      <span className="cl-banner__icon"><I size={18} strokeWidth={2} /></span>
      <div className="cl-banner__text">
        <div className="cl-banner__title">{title}</div>
        {children && <div className="cl-banner__body">{children}</div>}
      </div>
      {action && <div className="cl-banner__action">{action}</div>}
    </div>
  );
}

// ---------------- AlertCard ----------------
export interface AlertCardProps {
  title: { en: string; bn: string };
  /** Built by the backend from templates over computed facts; the frontend never generates the text. */
  message: { en: string; bn: string };
  /** The rule that fired, with its threshold and data window. */
  rule: { en: string; bn: string };
  facts: { en: string; bn: string }[];
  triggeredAt: string;
  onViewSource?: () => void;
  showEnglish?: boolean;
}
/** An early-warning alert, Bangla first, with the rule that fired and the facts the text was built from. */
export function AlertCard({ title, message, rule, facts, triggeredAt, onViewSource, showEnglish = true }: AlertCardProps) {
  const [open, setOpen] = React.useState(false);
  const id = React.useId();
  const lang = useLang();
  const t = (p: { en: string; bn: string }) => (lang === 'bn' ? p.bn : p.en);
  return (
    <article className="cl-alert">
      <header className="cl-alert__head">
        <span className="cl-alert__icon"><TrendingDown size={18} strokeWidth={2} /></span>
        <div>
          <h3 className="cl-alert__title cl-bn">{title.bn}</h3>
          <div className="cl-alert__sub">{title.en} · {formatDate(triggeredAt, { lang })}</div>
        </div>
      </header>
      <p className="cl-alert__bn cl-bn">{message.bn}</p>
      {showEnglish && <p className="cl-alert__en">{message.en}</p>}
      <div className="cl-alert__rule"><span className="cl-section-label">{t({ en: 'Rule', bn: 'নিয়ম' })}</span>{t(rule)}</div>
      <button type="button" className="cl-disclose" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        <ChevronDown size={14} strokeWidth={2.2} className={cx('cl-disclose__chev', open && 'is-open')} />{t({ en: 'Based on these facts', bn: 'যে তথ্যের ভিত্তিতে' })}
      </button>
      {open && <ul id={id} className="cl-alert__facts">{facts.map((f) => <li key={f.en}>{t(f)}</li>)}</ul>}
      {onViewSource && (
        <footer className="cl-alert__foot">
          <Button size="sm" variant="tinted" icon={FileText} onClick={onViewSource}>{t({ en: 'View sources', bn: 'উৎস দেখুন' })}</Button>
        </footer>
      )}
    </article>
  );
}

// ---------------- ChangeSummary ----------------
export interface ChangeLine { area: string; before: string; after: string; tone: 'warning' | 'critical' | 'info' | 'positive' }
export interface ChangeSummaryProps { title?: string; lines: readonly ChangeLine[]; uploadedAt?: string; onOpenLine?: (l: ChangeLine) => void }
/** "What changed" after a new week is uploaded: before → after for each recalculated area. */
export function ChangeSummary({ title = 'What changed', lines, uploadedAt, onOpenLine }: ChangeSummaryProps) {
  return (
    <section className="cl-changes" aria-live="polite">
      <header className="cl-changes__head">
        <h3 className="cl-changes__title">{title}</h3>
        {uploadedAt && <span className="cl-muted cl-foot">New week uploaded · {formatDate(uploadedAt)}</span>}
      </header>
      <ul>
        {lines.map((l, i) => (
          <li key={l.area} className={cx('cl-changes__line', `is-${l.tone}`)} style={{ animationDelay: `${i * 60}ms` }}>
            <span className="cl-changes__area">{l.area}</span>
            <span className="cl-changes__before">{l.before}</span>
            <ArrowRight size={14} strokeWidth={2} className="cl-changes__arrow" aria-label="changed to" />
            <button type="button" className="cl-changes__after" onClick={() => onOpenLine?.(l)}>{l.tone === 'critical' && <TriangleAlert size={13} strokeWidth={2.2} aria-hidden />}{l.after}</button>
          </li>
        ))}
      </ul>
    </section>
  );
}

// ---------------- EmptyState ----------------
export interface EmptyStateProps {
  icon?: LucideIcon;
  title: React.ReactNode;
  children?: React.ReactNode;
  action?: React.ReactNode;
}
export function EmptyState({ icon: I = Info, title, children, action }: EmptyStateProps) {
  return (
    <div className="cl-empty">
      <span className="cl-empty__icon"><I size={22} strokeWidth={1.75} /></span>
      <div className="cl-empty__title">{title}</div>
      {children && <p className="cl-empty__body">{children}</p>}
      {action}
    </div>
  );
}
