'use client';
// Shell + navigation shared by the sample screens.
import * as React from 'react';
import { Users, Bell, ScrollText, SlidersHorizontal, Gauge, LayoutGrid, Upload, Activity, GitMerge, ChartLine, CalendarRange, Gavel, ChevronLeft, Compass } from 'lucide-react';
import { cx, Lang, LangProvider, Masked, PrivacyProvider, T } from '../util';
import { Sidebar, Toolbar, TourBar } from '../chrome';
import { StatusChip } from '../core';
import { rina } from '../fixtures';

export const officerNav = [
  { id: 'branch', label: 'Branch', items: [
    { id: 'portfolio', label: 'Portfolio', icon: Users, badge: 8 },
    { id: 'alerts', label: 'Alerts', icon: Bell, badge: 4, badgeTone: 'critical' as const },
    { id: 'overrides', label: 'Override log', icon: ScrollText },
  ] },
  { id: 'settings', label: 'Evidence & policy', items: [
    { id: 'policy', label: 'Lender policy', icon: SlidersHorizontal },
    { id: 'model', label: 'Model card', icon: Gauge },
  ] },
  { id: 'demo', label: 'Demo', items: [{ id: 'tour', label: 'Guided tour', icon: Compass }] },
];

export const borrowerNav = [
  { id: 'profile', items: [
    { id: 'overview', label: 'Overview', icon: LayoutGrid },
    { id: 'intake', label: 'Intake', icon: Upload },
    { id: 'evidence', label: 'Evidence Map', icon: Activity },
    { id: 'reconcile', label: 'Reconcile', icon: GitMerge, badge: 1 },
    { id: 'assessment', label: 'Assessment', icon: ChartLine },
    { id: 'schedule', label: 'Schedule', icon: CalendarRange },
    { id: 'decision', label: 'Decision', icon: Gavel },
    { id: 'alerts', label: 'Alerts', icon: Bell, badge: 1, badgeTone: 'critical' as const },
  ] },
];

export function BorrowerHeader() {
  return (
    <div className="cl-bhead">
      <button type="button" className="cl-back"><ChevronLeft size={16} strokeWidth={2.2} />Portfolio</button>
      <div className="cl-bhead__row">
        <span className="cl-avatar cl-avatar--lg" aria-hidden>RB</span>
        <div>
          <div className="cl-bhead__name"><Masked value={rina.name} /></div>
          <div className="cl-bhead__sub">{rina.occupation} · Mirpur 10</div>
        </div>
      </div>
      <StatusChip status="watch" size="sm" />
    </div>
  );
}

export interface ShellProps {
  nav: 'officer' | 'borrower';
  active: string;
  height?: number;
  tour?: { step: number; title: string; caption: string } | false;
  drawer?: React.ReactNode;
  children: React.ReactNode;
  lang: Lang;
  onLang: (l: Lang) => void;
}
export function Shell({ nav, active, height = 900, tour, drawer, children, lang, onLang }: ShellProps) {
  return (
    <div className="cl-shell" style={{ height }}>
      <Toolbar inline lang={lang} onLangChange={onLang} synthetic={tour ? 'mockup' : true} />
      <div className="cl-shell__body">
        {nav === 'officer' ? <Sidebar sections={officerNav} value={active} /> : <Sidebar header={<BorrowerHeader />} sections={borrowerNav} value={active} />}
        <main className={cx('cl-main', drawer && 'has-drawer')}>{children}</main>
        {drawer}
      </div>
      {tour && <TourBar inline step={tour.step} total={11} title={tour.title} caption={tour.caption} />}
    </div>
  );
}

export interface ScreenProps {
  /** Starting language; the toolbar toggle switches it. */
  lang?: Lang;
  /** Privacy mode on at start (Demo Day default). */
  privacy?: boolean;
  /** Show the Round 1 guided-tour bar. */
  tour?: boolean;
  height?: number;
}
export function ScreenRoot({ privacy = true, lang = 'en', children }: { privacy?: boolean; lang?: Lang; children: (l: Lang, set: (l: Lang) => void) => React.ReactNode }) {
  const [l, setL] = React.useState<Lang>(lang);
  return <PrivacyProvider defaultEnabled={privacy}><LangProvider lang={l}>{children(l, setL)}</LangProvider></PrivacyProvider>;
}

export function Card({ title, subtitle, actions, children, className, pad = true }: { title?: React.ReactNode; subtitle?: React.ReactNode; actions?: React.ReactNode; children: React.ReactNode; className?: string; pad?: boolean }) {
  return (
    <section className={cx('cl-card', !pad && 'cl-card--flush', className)}>
      {(title || actions) && (
        <header className="cl-card__head">
          <div>
            {title && <h2 className="cl-card__title">{typeof title === 'string' ? <T>{title}</T> : title}</h2>}
            {subtitle && <p className="cl-card__sub">{subtitle}</p>}
          </div>
          {actions && <div className="cl-card__actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
}
