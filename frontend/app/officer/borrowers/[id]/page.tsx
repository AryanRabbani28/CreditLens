'use client';
import { useParams, useRouter } from 'next/navigation';
import { Upload, Activity, GitMerge, ChartLine, CalendarRange, Gavel, Bell } from 'lucide-react';
import { formatDate, Masked, useLang } from '@/components/creditlens/util';
import { Button, StatusChip } from '@/components/creditlens/core';
import { GroupedList, StatTile, TracedFigure } from '@/components/creditlens/data';
import { Banner } from '@/components/creditlens/feedback';
import { useBorrower } from '@/lib/data/hooks';
import { existingInstalment, rina, summary } from '@/components/creditlens/fixtures';
import { RinaOnlyEmpty } from '@/components/app/RinaOnly';
import { useDemo } from '@/components/app/Providers';

const TABS = [
  { id: 'intake', title: 'Intake', sub: 'Consent, statements, ledger photos, declarations', icon: Upload },
  { id: 'evidence', title: 'Evidence Map', sub: 'Every figure opens its source', icon: Activity },
  { id: 'reconcile', title: 'Reconcile', sub: 'One possible duplicate to review', icon: GitMerge },
  { id: 'assessment', title: 'Assessment', sub: 'Forecast and affordability', icon: ChartLine },
  { id: 'schedule', title: 'Schedule', sub: 'Rigid and fitted repayment schedules', icon: CalendarRange },
  { id: 'decision', title: 'Decision', sub: 'Approve, modify or decline', icon: Gavel },
  { id: 'alerts', title: 'Alerts', sub: 'Early warnings and new weeks', icon: Bell },
];

export default function Overview() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { newWeekUploaded } = useDemo();
  const lang = useLang();
  const { data: b, error, isPending, refetch } = useBorrower(id);
  if (isPending) return <span className="cl-skeleton" role="status" aria-busy="true" />;
  if (error || !b) {
    return (
      <Banner tone="critical" title={lang === 'bn' ? 'ঋণগ্রহীতার তথ্য লোড করা যায়নি' : "Couldn't load this borrower"}
        action={<Button onClick={() => refetch()}>{lang === 'bn' ? 'আবার চেষ্টা করুন' : 'Try again'}</Button>}>
        {lang === 'bn' ? 'একটু পরে আবার চেষ্টা করুন।' : 'Try again in a moment.'}
      </Banner>
    );
  }
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><Masked value={b.name} /></h1>
          <p className="cl-pagehead__sub">{b.occupation} · {b.area} · {lang === 'bn' ? 'হালনাগাদ' : 'updated'} {formatDate(b.lastUpdated, { lang })}</p>
        </div>
        <StatusChip status={id === 'rina' && newWeekUploaded ? 'alert' : b.status} />
      </div>
      {id !== 'rina' ? <RinaOnlyEmpty /> : (
        <>
          <div className="cl-grid cl-grid--4">
            <StatTile label="Reconciled income, last week" figure={<TracedFigure value={summary.reconciledLastWeek} provenance="inferred" label="Reconciled income, week of 30 Nov" size="xl" onOpen={() => router.push('/officer/borrowers/rina/evidence')} />} caption="Statement + ledger, duplicate removed" />
            <StatTile label="Average weekly income" figure={<TracedFigure value={summary.avgWeeklyIncome} provenance="observed" label="Average weekly income" size="xl" onOpen={() => router.push('/officer/borrowers/rina/evidence')} />} caption={`Volatility ${summary.volatility}%`} />
            <StatTile label="Lean weeks" figure={<TracedFigure value={summary.leanWeeks} unit="weeks" provenance="observed" label="Lean weeks in 16" size="xl" />} caption={`of ${rina.weeksOfRecords} · below BDT 11,000`} />
            <StatTile label="Existing instalment" figure={<TracedFigure value={existingInstalment} provenance="observed" label="Existing weekly instalment" size="xl" onOpen={() => router.push('/officer/borrowers/rina/evidence')} />} caption="Weekly · NGO loan" />
          </div>
          <GroupedList sections={[{ id: 'tabs', header: 'Go to', rows: TABS.map((t) => { const I = t.icon; return { id: t.id, title: t.title, subtitle: t.sub, leading: <I size={18} strokeWidth={1.75} />, accessory: 'chevron' as const, onClick: () => router.push(`/officer/borrowers/rina/${t.id}`) }; }) }]} />
        </>
      )}
    </>
  );
}
