// /officer — Portfolio dashboard (tour step 2).
import * as React from 'react';
import { Plus, Search, ChevronRight } from 'lucide-react';
import { cx, formatBDT, formatDate, Masked } from '../util';
import { Button, SegmentedControl, StatusChip } from '../core';
import { StatTile, TracedFigure } from '../data';
import { borrowers } from '../fixtures';
import { Card, ScreenProps, ScreenRoot, Shell } from './shared';

const initials = (n: string) => n.split(' ').map((w) => w[0]).join('').slice(0, 2);

export function PortfolioScreen({ lang, privacy = true, tour = true, height = 1060 }: ScreenProps) {
  const [filter, setFilter] = React.useState<'all' | 'alerts' | 'stale'>('all');
  const rows = borrowers.filter((b) => (filter === 'alerts' ? b.openAlerts > 0 : filter === 'stale' ? b.status === 'stale' : true));
  return (
    <ScreenRoot privacy={privacy} lang={lang}>
      {(l, setL) => (
        <Shell nav="officer" active="portfolio" height={height} lang={l} onLang={setL}
          tour={tour && { step: 2, title: 'Portfolio', caption: 'Each borrower has a status, never a score. Rina is on Watch: open her profile.' }}>
          <div className="cl-pagehead">
            <div>
              <h1 className="large-title">Portfolio</h1>
              <p className="cl-pagehead__sub">8 borrowers · Mirpur branch · updated {formatDate('2026-12-04')}</p>
            </div>
            <Button variant="filled" icon={Plus}>Add borrower</Button>
          </div>

          <div className="cl-grid cl-grid--4">
            <StatTile label="Active borrowers" figure={<TracedFigure value={8} unit="count" provenance="observed" label="Active borrowers" size="xl" />} caption="2 started this month" />
            <StatTile label="Open alerts" figure={<TracedFigure value={4} unit="count" provenance="inferred" label="Open alerts" size="xl" />} caption="Rules fired on new uploads" />
            <StatTile label="Lean weeks ahead" figure={<TracedFigure value={4} unit="weeks" provenance="forecast" label="Lean weeks in the next 4 weeks, all borrowers" size="xl" />} caption="Across 3 borrowers, next 4 weeks" />
            <StatTile label="Stale records" figure={<TracedFigure value={1} unit="count" provenance="observed" label="Borrowers with stale records" size="xl" />} caption="No upload for 14+ days" />
          </div>

          <Card pad={false} title="Borrowers" actions={
            <>
              <label className="cl-search"><Search size={15} strokeWidth={2} /><input placeholder="Search name or area" aria-label="Search borrowers" /></label>
              <SegmentedControl size="sm" label="Filter" value={filter} onChange={setFilter}
                options={[{ value: 'all', label: 'All' }, { value: 'alerts', label: 'Alerts' }, { value: 'stale', label: 'Stale' }]} />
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
                  {rows.map((b) => (
                    <tr key={b.id} className="is-link" tabIndex={0}>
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
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </Shell>
      )}
    </ScreenRoot>
  );
}
