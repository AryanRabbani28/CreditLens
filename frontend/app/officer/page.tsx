'use client';
import * as React from 'react';
import { useRouter } from 'next/navigation';
import { Plus, Search, ChevronRight, ArrowUpRight } from 'lucide-react';
import { cx, formatBDT, formatDate, Masked, useLang } from '@/components/creditlens/util';
import { Button, SegmentedControl, StatusChip } from '@/components/creditlens/core';
import { TracedFigure } from '@/components/creditlens/data';
import { borrowers } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { useDemo } from '@/components/app/Providers';

const initials = (n: string) => n.split(' ').map((w) => w[0]).join('').slice(0, 2);

export default function Portfolio() {
  const router = useRouter();
  const { newWeekUploaded } = useDemo();
  const [filter, setFilter] = React.useState<'all' | 'alerts' | 'stale'>('all');
  const [q, setQ] = React.useState('');
  const needle = q.trim().toLowerCase();
  const rows = borrowers
    .filter((b) => (filter === 'alerts' ? b.openAlerts > 0 : filter === 'stale' ? b.status === 'stale' : true))
    .filter((b) => !needle || b.name.toLowerCase().includes(needle) || b.area.toLowerCase().includes(needle));
  const lang = useLang();
  const borrowersFig = <TracedFigure value={8} unit="count" provenance="observed" label="Active borrowers" size="xl" />;
  const alertsFig = <TracedFigure value={4} unit="count" provenance="inferred" label="Open alerts" size="xl" />;
  const leanFig = <TracedFigure value={4} unit="count" provenance="forecast" label="Lean weeks in the next 4 weeks, all borrowers" size="xl" />;
  return (
    <>
      <div className="app-dateline">
        <span>Friday, 4 December</span>
        <SegmentedControl size="md" label="Filter" value={filter} onChange={setFilter}
          options={[{ value: 'all', label: 'All' }, { value: 'alerts', label: 'Alerts' }, { value: 'stale', label: 'Stale' }]} />
      </div>
      {lang === 'bn' ? (
        <h1 className="app-greeting" lang="bn">
          শুভ সন্ধ্যা, তানিয়া। <span className="is-muted">আপনার</span>{' '}
          {borrowersFig} জন ঋণগ্রহীতা<span className="is-muted">,</span>{' '}
          {alertsFig}টি খোলা সতর্কতা <span className="is-muted">এবং আগামী মাসে</span>{' '}
          {leanFig}টি কম আয়ের সপ্তাহ <span className="is-muted">আছে।</span>
        </h1>
      ) : (
        <h1 className="app-greeting">
          Good evening, Tania. <span className="is-muted">You have</span>{' '}
          {borrowersFig} borrowers<span className="is-muted">,</span>{' '}
          {alertsFig} open alerts <span className="is-muted">and</span>{' '}
          {leanFig} lean weeks{' '}
          <span className="is-muted">ahead in the next month.</span>
        </h1>
      )}
      <div className="app-trends">
        <span><ArrowUpRight size={14} strokeWidth={2} />2 started this month</span>
        <span><ArrowUpRight size={14} strokeWidth={2} />1 stale record (23 days)</span>
      </div>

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
                    <td><StatusChip status={b.id === 'rina' && newWeekUploaded ? 'alert' : b.status} size="sm" detail={b.status === 'stale' ? `${b.daysSinceUpdate} days` : undefined} /></td>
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
    </>
  );
}
