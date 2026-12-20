'use client';
import { usePathname, useRouter } from 'next/navigation';
import { TourBar } from '@/components/creditlens/chrome';

const TOUR = [
  { path: '/', title: 'Welcome', caption: 'Start here: what CreditLens does, who pays and who benefits. Press Next to begin.' },
  { path: '/officer', title: 'Portfolio', caption: 'Each borrower has a status, never a score. Each status comes from that borrower\'s records. Open the tea-stall owner in Mirpur 10.' },
  { path: '/officer/borrowers/rina/intake', title: 'Consent & intake', caption: 'Consent first, then bKash statements, ledger photos and declarations.' },
  { path: '/officer/borrowers/rina/evidence', title: 'Evidence Map', caption: 'Click any figure to see the statement row or ledger photo behind it.' },
  { path: '/officer/borrowers/rina/reconcile', title: 'Reconciliation', caption: 'Some payments appear in both the ledger and bKash. The officer confirms each one, so it is counted once.' },
  { path: '/officer/borrowers/rina/assessment', title: 'Forecast & affordability', caption: 'The cautious P25 estimate, not the median, drives the instalment. Every bar opens its evidence.' },
  { path: '/officer/borrowers/rina/schedule', title: 'Schedule', caption: 'Same loan, same total: the fitted schedule moves money away from weeks where the instalment is above cautious capacity.' },
  { path: '/officer/borrowers/rina/decision', title: 'Decision', caption: 'The officer decides. Modify or Decline needs a reason, and every decision lands in the override log.' },
  { path: '/officer/borrowers/rina/alerts', title: 'Early warning', caption: 'A new week arrives: the lean-week map, affordability and schedule recalculate, and a Bangla alert explains why.' },
  { path: '/borrower/passport', title: 'Passport', caption: 'The borrower chooses what to share, gets a QR link, sees who viewed it and can revoke access.' },
  { path: '/model-card', title: 'Model card', caption: 'How the forecast is checked against two baselines, measured on synthetic borrowers only: an engine check, not real-world accuracy.' },
];

export const normPath = (p: string | null) => (p && p.length > 1 ? p.replace(/\/$/, '') : p ?? '/');

export function Tour() {
  const router = useRouter();
  const path = normPath(usePathname());
  const i = TOUR.findIndex((t) => t.path === path);
  if (i < 0) return null;
  const t = TOUR[i];
  return (
    <TourBar step={i + 1} total={TOUR.length} title={t.title} caption={t.caption}
      onBack={() => router.push(TOUR[i - 1].path)} onNext={() => router.push(i === TOUR.length - 1 ? '/' : TOUR[i + 1].path)} />
  );
}
