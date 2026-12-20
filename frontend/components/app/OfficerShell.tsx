'use client';
import * as React from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { ChevronLeft, PanelLeft } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { Toolbar } from '@/components/creditlens/chrome';
import { Button, SegmentedControl, StatusChip } from '@/components/creditlens/core';
import { Banner } from '@/components/creditlens/feedback';
import { useAlerts, useBorrower, useBorrowers, useReconciliation } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import { cx, Masked, useLang } from '@/components/creditlens/util';
import { borrowerNav, officerNav } from '@/components/creditlens/screens/shared';
import { normPath } from './Tour';
import { useSetLang } from './Providers';

const OFFICER_PATH: Record<string, string> = {
  portfolio: '/officer', alerts: '/officer/borrowers/rina/alerts', overrides: '/officer/overrides',
  policy: '/officer/settings/policy', model: '/model-card', tour: '/',
};
const initials = (n: string) => n.split(' ').map((w) => w[0]).join('').slice(0, 2);

/** Officer · Borrower switch, centred in the top bar. */
export function ModeSwitch() {
  const router = useRouter();
  const path = normPath(usePathname());
  const mode = path.startsWith('/borrower') || path.startsWith('/p/') ? 'borrower' : 'officer';
  return (
    <SegmentedControl size="sm" label="Area" value={mode} onChange={(v) => router.push(v === 'officer' ? '/officer' : '/borrower/passport')}
      options={[{ value: 'officer', label: 'Officer' }, { value: 'borrower', label: 'Borrower' }]} />
  );
}

interface RailItem { id: string; label: string; icon?: LucideIcon; badge?: number | string; badgeTone?: string }

const TIP_ROW = 32;

function Rail({ items, value, onPick }: { items: RailItem[]; value?: string; onPick: (id: string) => void }) {
  const [open, setOpen] = React.useState(false);
  const [tip, setTip] = React.useState<{ i: number; y: number; x: number; w: number; shown: boolean; jump: boolean } | null>(null);
  const navRef = React.useRef<HTMLElement>(null);
  const rowRefs = React.useRef<(HTMLSpanElement | null)[]>([]);
  const labels = [open ? 'Collapse navigation' : 'Expand navigation', ...items.map((it) => it.label)];
  const show = (i: number, el: HTMLElement) => {
    const r = el.getBoundingClientRect();
    const y = r.top + r.height / 2, x = navRef.current!.getBoundingClientRect().right + 8, w = rowRefs.current[i]?.offsetWidth ?? 0;
    setTip((t) => ({ i, y, x, w, shown: true, jump: !t?.shown }));
  };
  const hide = () => setTip((t) => t && { ...t, shown: false });
  const hov = (i: number) => ({
    onPointerEnter: (e: React.PointerEvent<HTMLElement>) => show(i, e.currentTarget),
    onFocus: (e: React.FocusEvent<HTMLElement>) => e.currentTarget.matches(':focus-visible') && show(i, e.currentTarget),
    onBlur: () => !navRef.current?.matches(':hover') && hide(),
  });
  return (
    <>
      <nav ref={navRef} className={cx('app-rail', open && 'is-open')} aria-label="Sections" onPointerLeave={hide}>
        <button type="button" className="app-rail__btn app-rail__toggle" aria-expanded={open} aria-label={labels[0]} onClick={() => setOpen(!open)} {...hov(0)}>
          <PanelLeft size={18} strokeWidth={1.75} />
        </button>
        {items.map((it, n) => {
          const I = it.icon;
          return (
            <button key={it.id} type="button" className={cx('app-rail__btn', it.id === value && 'is-on')} aria-label={it.label} aria-current={it.id === value ? 'page' : undefined} onClick={() => onPick(it.id)} {...hov(n + 1)}>
              <span className="app-rail__icon">
                {I && <I size={18} strokeWidth={1.75} />}
                {it.badge != null && <span className={cx('app-rail__badge', it.badgeTone === 'critical' && 'is-critical')} aria-hidden>{it.badge}</span>}
              </span>
              <span className="app-rail__label">{it.label}</span>
            </button>
          );
        })}
      </nav>
      {!open && (
        <div className={cx('app-rail__tip', tip?.shown && 'is-shown', tip?.jump && 'is-jump')} aria-hidden style={{ left: tip?.x ?? 0, top: tip?.y ?? 0, width: tip?.w ?? 0 }}>
          <div className="app-rail__tips" style={{ transform: `translateY(${-(tip?.i ?? 0) * TIP_ROW}px)` }}>
            {labels.map((l, i) => <span key={i} ref={(el) => { rowRefs.current[i] = el; }} className="app-rail__tiprow">{l}</span>)}
          </div>
        </div>
      )}
    </>
  );
}

function BorrowerLine({ id }: { id: string }) {
  const lang = useLang();
  const { data: b, error, isPending, refetch } = useBorrower(id);
  if (isPending) {
    return <div className="app-dateline app-identity" aria-busy="true"><span className="cl-skeleton" style={{ width: '16rem' }} /></div>;
  }
  if (error || !b) {
    const notFound = error instanceof ApiError && error.code === 'BORROWER_NOT_FOUND';
    return (
      <div className="app-dateline app-identity">
        <span>{notFound ? (lang === 'bn' ? 'ঋণগ্রহীতাকে পাওয়া যায়নি' : 'Borrower not found') : (lang === 'bn' ? 'এই ঋণগ্রহীতার তথ্য লোড করা যায়নি' : "Couldn't load this borrower")}</span>
        {!notFound && <Button size="sm" onClick={() => refetch()}>{lang === 'bn' ? 'আবার চেষ্টা করুন' : 'Try again'}</Button>}
      </div>
    );
  }
  return (
    <>
      <div className="app-dateline app-identity">
        <span className="cl-avatar" aria-hidden>{initials(b.name)}</span>
        <span><Masked value={b.name} /> · {b.occupation} · {b.area}</span>
        <StatusChip status={b.status} size="sm" />
      </div>
      {b.status === 'stale' && (
        <Banner tone="warning" title={`Records last updated ${b.daysSinceUpdate} days ago. Stale records cannot support a current health assessment.`} />
      )}
    </>
  );
}

/** Badges are live counts; none while loading, on error or at zero. */
function BorrowerRail({ id, value }: { id: string; value: string }) {
  const router = useRouter();
  const pending = useReconciliation(id).data?.candidates.filter((c) => c.status === 'pending').length;
  const alerts = useAlerts(id).data?.length;
  const items: RailItem[] = [
    { id: 'back', label: 'Back to portfolio', icon: ChevronLeft },
    ...(borrowerNav[0].items as RailItem[]).map((i) => {
      const n = i.id === 'reconcile' ? pending : i.id === 'alerts' ? alerts : undefined;
      return { ...i, badge: n || undefined };
    }),
  ];
  return (
    <Rail items={items} value={value}
      onPick={(t) => router.push(t === 'back' ? '/officer' : `/officer/borrowers/${id}${t === 'overview' ? '' : '/' + t}`)} />
  );
}

export function OfficerShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = normPath(usePathname());
  const lang = useLang();
  const setLang = useSetLang();
  const m = path.match(/^\/officer\/borrowers\/([^/]+)(?:\/([^/]+))?/);
  const id = m?.[1];
  const officerActive = path === '/officer' ? 'portfolio' : path === '/officer/overrides' ? 'overrides' : path.startsWith('/officer/settings') ? 'policy' : '';
  const borrowers = useBorrowers().data;
  const counts: Record<string, number | undefined> = {
    portfolio: borrowers?.length,
    alerts: borrowers?.reduce((n, b) => n + b.openAlerts, 0),
  };
  const officerItems = (officerNav.flatMap((s) => s.items) as RailItem[])
    .map((i) => (i.id in counts ? { ...i, badge: counts[i.id] || undefined } : i));
  return (
    <div className="cl-shell is-app">
      <Toolbar lang={lang} onLangChange={setLang} title={<ModeSwitch />} />
      <div className="cl-shell__body">
        {id ? (
          <BorrowerRail id={id} value={m?.[2] ?? 'overview'} />
        ) : (
          <Rail items={officerItems} value={officerActive} onPick={(t) => router.push(OFFICER_PATH[t])} />
        )}
        <main className="cl-main">
          {id && <BorrowerLine id={id} />}
          {children}
        </main>
      </div>
    </div>
  );
}
