'use client';
import { formatDate, Masked, T } from '@/components/creditlens/util';
import { StatTile, TracedFigure } from '@/components/creditlens/data';
import { EmptyState } from '@/components/creditlens/feedback';
import { ParticleBars } from '@/components/creditlens/charts';
import { borrowers } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { useDemo } from '@/components/app/Providers';
import { REASONS, seededDecisions } from '@/lib/mock';
import { ScrollText } from 'lucide-react';

const OUTCOME = { approve: 'Approve', modify: 'Modify', decline: 'Decline' };

export default function Overrides() {
  const { decisions } = useDemo();
  const rows = [...seededDecisions, ...decisions];
  const counts = REASONS.map((r) => ({ ...r, n: rows.filter((d) => d.reasonCode === r.code).length }));
  const top = counts.reduce((a, b) => (b.n > a.n ? b : a));
  const overrides = rows.filter((d) => d.outcome !== 'approve').length;
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Override log</T></h1>
          <p className="cl-pagehead__sub">Decisions that differ from the recommendation, with the reason the officer gave</p>
        </div>
      </div>
      <div className="cl-grid cl-grid--4">
        <StatTile label="Decisions" figure={<TracedFigure value={rows.length} unit="count" provenance="observed" label="Decisions" size="xl" />} caption="Seeded and this session" />
        <StatTile label="Overrides" figure={<TracedFigure value={overrides} unit="count" provenance="observed" label="Overrides" size="xl" />} caption={`of ${rows.length} decisions differ from the recommendation`} />
        <StatTile label="Top reason" figure={<span className="title-2">{top.n ? top.en : '—'}</span>} caption={top.n ? `${top.n} ${top.n === 1 ? 'decision' : 'decisions'}` : undefined} />
      </div>

      <Card title="By reason code">
        <ParticleBars bars={counts.map((c) => ({ key: c.code, label: c.en, value: c.n }))} unit={['decision', 'decisions']} caption="Overrides by reason code" />
      </Card>

      <Card pad={false} title="Decisions">
        {rows.length === 0 ? (
          <EmptyState icon={ScrollText} title="No decisions yet">Every Modify or Decline is recorded here with its reason, so the branch can see where the recommendation and the officer differ.</EmptyState>
        ) : (
          <div className="cl-table-wrap">
            <table className="cl-table">
              <thead><tr><th scope="col">Date</th><th scope="col">Borrower</th><th scope="col">Recommendation</th><th scope="col">Decision</th><th scope="col">Reason code</th><th scope="col" className="app-th-wide">Reason</th><th scope="col">Officer</th></tr></thead>
              <tbody>
                {rows.map((d) => (
                  <tr key={d.id}>
                    <td className="cl-nowrap cl-muted">{formatDate(d.date, { short: true })}</td>
                    <td><Masked value={borrowers.find((b) => b.id === d.borrowerId)?.name ?? d.borrowerId} /></td>
                    <td>{d.recommendation}</td>
                    <td className="cl-strong">{OUTCOME[d.outcome]}</td>
                    <td>{d.reasonCode ? REASONS.find((r) => r.code === d.reasonCode)?.en : <span className="cl-muted">—</span>}</td>
                    <td>{d.reasonText ?? <span className="cl-muted">—</span>}</td>
                    <td className="cl-nowrap">{d.officer}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
