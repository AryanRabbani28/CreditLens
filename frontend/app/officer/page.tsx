'use client';
import * as React from 'react';
import { useRouter } from 'next/navigation';
import { Plus, Search, ChevronRight, ArrowUpRight } from 'lucide-react';
import { cx, formatBDT, formatDate, formatWeekdayDate, Masked, useLang } from '@/components/creditlens/util';
import { Button, SegmentedControl, StatusChip } from '@/components/creditlens/core';
import { Banner, EmptyState } from '@/components/creditlens/feedback';
import { TracedFigure } from '@/components/creditlens/data';
import { Card } from '@/components/creditlens/screens/shared';
import { useBorrowers } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';

const initials = (n: string) => n.split(' ').map((w) => w[0]).join('').slice(0, 2);

export default function Portfolio() {
  const router = useRouter();
  const [filter, setFilter] = React.useState<'all' | 'alerts' | 'stale' | 'lean'>('all');
  const [q, setQ] = React.useState('');
  const tableRef = React.useRef<HTMLDivElement>(null);
  const needle = q.trim().toLowerCase();
  const { data: borrowers = [], error, isPending, refetch } = useBorrowers();
  const rows = borrowers
    .filter((b) => (filter === 'alerts' ? b.openAlerts > 0 : filter === 'stale' ? b.status === 'stale' : filter === 'lean' ? b.leanWeeksNext4 > 0 : true))
    .filter((b) => !needle || b.name.toLowerCase().includes(needle) || b.area.toLowerCase().includes(needle));
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const showRows = (f: typeof filter) => () => {
    setFilter(f);
    tableRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  // newest update date across borrowers; ISO dates sort as strings
  const asOf = borrowers.map((b) => b.lastUpdated.slice(0, 10)).sort().at(-1);
  const staleDays =borrowers.filter((b) => b.status === 'stale').map((b) => b.daysSinceUpdate);
  const newCount = borrowers.filter((b) => b.status === 'new').length;
  const borrowersFig = <TracedFigure value={borrowers.length} unit="count" provenance="observed" label="Active borrowers" size="xl" onOpen={showRows('all')} />;
  const alertsFig = <TracedFigure value={borrowers.reduce((n, b) => n + b.openAlerts, 0)} unit="count" provenance="inferred" label="Open alerts" size="xl" onOpen={showRows('alerts')} />;
  const leanFig = <TracedFigure value={borrowers.reduce((n, b) => n + b.leanWeeksNext4, 0)} unit="count" provenance="forecast" label="Lean weeks in the next 4 weeks, all borrowers" size="xl" onOpen={showRows('lean')} />;
  return (
    <>
      <div className="app-dateline">
        <span>{asOf && formatWeekdayDate(asOf, lang)}</span>
        <SegmentedControl size="md" label="Filter" value={filter} onChange={setFilter}
          options={[{ value: 'all', label: t('All', 'সব') }, { value: 'alerts', label: t('Alerts', 'সতর্কতা') }, { value: 'stale', label: t('Stale', 'পুরোনো') }, { value: 'lean', label: t('Lean weeks', 'কম আয়ের সপ্তাহ') }]} />
      </div>
      {isPending ? (
        <Card title="Borrowers">
          <div className="cl-skeleton-rows" role="status" aria-busy="true">
            <span className="cl-sr-only">{lang === 'bn' ? 'ঋণগ্রহীতাদের তথ্য লোড হচ্ছে…' : 'Loading borrowers…'}</span>
            <span className="cl-skeleton" /><span className="cl-skeleton" /><span className="cl-skeleton" />
          </div>
        </Card>
      ) : error ? (
        <Banner tone="critical" title={lang === 'bn' ? 'ঋণগ্রহীতাদের তথ্য লোড করা যায়নি' : "Couldn't load borrowers"}
          action={<Button onClick={() => refetch()}>{lang === 'bn' ? 'আবার চেষ্টা করুন' : 'Try again'}</Button>}>
          {error instanceof ApiError && error.code === 'NETWORK_ERROR'
            ? (lang === 'bn' ? 'CreditLens সার্ভার থেকে সাড়া পাওয়া যায়নি। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।' : "The CreditLens server didn't respond. Check your connection, then try again.")
            : (lang === 'bn' ? 'আমাদের দিকে একটি সমস্যা হয়েছে। একটু পরে আবার চেষ্টা করুন।' : 'Something went wrong on our side. Try again in a moment.')}
        </Banner>
      ) : borrowers.length === 0 ? (
        <EmptyState title={lang === 'bn' ? 'এখনো কোনো ঋণগ্রহীতা নেই' : 'No borrowers yet'}>
          {lang === 'bn' ? 'প্রমাণ সংগ্রহ শুরু করতে একজন ঋণগ্রহীতা যোগ করুন।' : 'Add a borrower to start building their evidence.'}
        </EmptyState>
      ) : (
        <>
          {lang === 'bn' ? (
            <h1 className="app-greeting" lang="bn">
              শুভ সন্ধ্যা, <Masked value="তানিয়া" />। <span className="is-muted">আপনার</span>{' '}
              {borrowersFig} জন ঋণগ্রহীতা<span className="is-muted">,</span>{' '}
              {alertsFig}টি খোলা সতর্কতা <span className="is-muted">এবং আগামী মাসে</span>{' '}
              {leanFig}টি কম আয়ের সপ্তাহ <span className="is-muted">আছে।</span>
            </h1>
          ) : (
            <h1 className="app-greeting">
              Good evening, <Masked value="Tania" />. <span className="is-muted">You have</span>{' '}
              {borrowersFig} borrowers<span className="is-muted">,</span>{' '}
              {alertsFig} open alerts <span className="is-muted">and</span>{' '}
              {leanFig} lean weeks{' '}
              <span className="is-muted">ahead in the next month.</span>
            </h1>
          )}
          <div className="app-trends">
            {newCount > 0 && <span><ArrowUpRight size={14} strokeWidth={2} />{lang === 'bn' ? `${newCount} জন নতুন আবেদনকারী` : `${newCount} new ${newCount === 1 ? 'applicant' : 'applicants'}`}</span>}
            {staleDays.length > 0 && <span><ArrowUpRight size={14} strokeWidth={2} />{staleDays.length} stale {staleDays.length === 1 ? 'record' : 'records'} ({Math.max(...staleDays)} days)</span>}
          </div>

          <div ref={tableRef}>
          <Card pad={false} title="Borrowers" actions={
            <>
              <label className="cl-search"><Search size={15} strokeWidth={2} /><input placeholder="Search name or area" aria-label="Search borrowers" value={q} onChange={(e) => setQ(e.target.value)} /></label>
              <Button variant="filled" icon={Plus}>Add borrower</Button>
            </>
          }>
            <div className="cl-table-wrap">
              <table className="cl-table cl-table--rows">
                <thead>
                  <tr>
                    <th scope="col">Borrower</th>
                    <th scope="col">Status</th>
                    <th scope="col">Next instalment</th>
                    <th scope="col">Lean weeks · next 4</th>
                    <th scope="col" className="is-num">Alerts</th>
                    <th scope="col">Last updated</th>
                    <th aria-label="Open" />
                  </tr>
                </thead>
                <tbody>
                  {rows.length === 0 && (
                    <tr><td colSpan={7} className="cl-muted">{lang === 'bn' ? 'এই ফিল্টারে কোনো ঋণগ্রহীতা নেই।' : 'No borrowers match this filter.'}</td></tr>
                  )}
                  {rows.map((b) => {
                    const open = () => router.push(`/officer/borrowers/${b.id}`);
                    return (
                      <tr key={b.id} className="is-link" tabIndex={0} onClick={open} onKeyDown={(e) => e.key === 'Enter' && open()}>
                        <td>
                          <div className="cl-person">
                            <span className="cl-avatar" aria-hidden>{initials(b.name)}</span>
                            <div><div className="cl-person__name"><Masked value={b.name} /></div><div className="cl-person__sub">{b.occupation} · {b.area}</div></div>
                          </div>
                        </td>
                        <td><StatusChip status={b.status} size="sm" detail={b.status === 'stale' ? `${b.daysSinceUpdate} days` : undefined} /></td>
                        <td>{b.nextInstalment ? <><div className="cl-strong">{formatBDT(b.nextInstalment.amount)}</div><div className="cl-person__sub">{formatDate(b.nextInstalment.date, { short: true })}</div></> : <span className="cl-muted">—</span>}</td>
                        <td>
                          <span className="cl-leanmeter" role="img" aria-label={`${b.leanWeeksNext4} of the next 4 weeks lean`}>
                            {[0, 1, 2, 3].map((i) => <i key={i} className={cx(i < b.leanWeeksNext4 && 'is-lean')} />)}
                          </span>
                          <span className="cl-muted cl-foot">{b.leanWeeksNext4} of 4</span>
                        </td>
                        <td className="is-num">{b.openAlerts ? <span className="cl-count is-critical">{b.openAlerts}</span> : <span className="cl-muted">0</span>}</td>
                        <td className={cx('cl-nowrap', b.daysSinceUpdate > 14 && 'cl-warn-text')}>{b.daysSinceUpdate === 0 ? 'Today' : b.daysSinceUpdate === 1 ? 'Yesterday' : `${b.daysSinceUpdate} days ago`}</td>
                        <td className="cl-rowchev"><ChevronRight size={16} strokeWidth={2} /></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>
          </div>
        </>
      )}
    </>
  );
}
