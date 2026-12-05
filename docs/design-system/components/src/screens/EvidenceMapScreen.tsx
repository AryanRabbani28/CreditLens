// /officer/borrowers/[id]/evidence — Evidence Map with the evidence drawer docked (tour step 4).
import * as React from 'react';
import { formatDate, Provenance } from '../util';
import { SegmentedControl, ProvenanceTag, StatusChip } from '../core';
import { CoverageBar, StatTile, TracedFigure, TransactionTable } from '../data';
import { CashFlowChart } from '../charts';
import { EvidenceDrawer, EvidenceSource, LedgerPhotoViewer, StatementPageViewer } from '../evidence';
import { existingInstalment, ledger, rina, statementPage, summary, transactions, weekly } from '../fixtures';
import { Card, ScreenProps, ScreenRoot, Shell } from './shared';

type Key = 'digital' | 'ledger' | 'reconciled' | 'instalment' | 'row';
const monthly = [
  { weekStart: '2026-08-01', label: 'Aug', inflow: 42900, outflow: 30600, lean: false },
  { weekStart: '2026-09-01', label: 'Sep', inflow: 47600, outflow: 37100, lean: true },
  { weekStart: '2026-10-01', label: 'Oct', inflow: 53100, outflow: 39700, lean: false },
  { weekStart: '2026-11-01', label: 'Nov', inflow: 69350, outflow: 50500, lean: false },
];
const rowSrc = (i: number, n: number): EvidenceSource => {
  const r = statementPage.rows[i];
  return { id: 'r' + i, n, kind: 'statement_row', title: r.pii ? `${r.desc} ${r.pii}` : r.desc, meta: `Statement p.1 · row ${i + 1} · ${r.date}`, amount: r.credit ?? -(r.debit ?? 0) };
};
const DRAWERS: Record<Key, { label: string; value: number; provenance: Provenance; src: string; sources: EvidenceSource[]; view: 'statement' | 'ledger'; rows?: number[] }> = {
  digital: { label: 'Digital income · week of 30 Nov', value: 6350, provenance: 'observed', src: 'bKash statement', view: 'statement', rows: [0, 1, 5], sources: [rowSrc(0, 1), rowSrc(1, 2), rowSrc(5, 3), { id: 'c1', kind: 'correction', title: 'Row 1 recategorised: Cash-in → Business income', meta: 'Officer Tania · 4 Dec 2026' }] },
  ledger: { label: 'Ledger income · week of 30 Nov', value: 5000, provenance: 'declared', src: 'paper ledger', view: 'ledger', sources: ledger.entries.filter((e) => e.type === 'income').map((e) => ({ id: e.id, n: e.n, kind: 'ledger_entry' as const, title: e.note, meta: `Photo 1 · entry ${e.n} · ${formatDate(e.date, { short: true })}`, amount: e.amount })) },
  reconciled: { label: 'Reconciled income · week of 30 Nov', value: 9850, provenance: 'observed', src: 'statement + ledger', view: 'statement', rows: [0, 1, 5], sources: [rowSrc(0, 1), rowSrc(1, 2), rowSrc(5, 3), { id: 'led', kind: 'ledger_entry', title: '5 ledger entries (photo 1)', meta: 'Declared · BDT 5,000', amount: 5000 }, { id: 'dup', kind: 'correction', title: 'Confirmed duplicate removed', meta: 'Row 2 = ledger entry 2 · Officer Tania', amount: -1500 }] },
  instalment: { label: 'Existing instalment', value: 1500, provenance: 'observed', src: 'bKash statement', view: 'statement', rows: [3], sources: [rowSrc(3, 1), { id: 'd1', kind: 'declaration', title: 'NGO loan, BDT 1,500 weekly, 18 weeks left', meta: 'Declared by borrower · 2 Dec 2026' }] },
  row: { label: 'Transaction', value: 0, provenance: 'observed', src: 'bKash statement', view: 'statement', rows: [0], sources: [] },
};

export function EvidenceMapScreen({ lang, privacy = true, tour = true, height = 1180 }: ScreenProps) {
  const [period, setPeriod] = React.useState<'weekly' | 'monthly'>('weekly');
  const [key, setKey] = React.useState<Key | null>('digital');
  const [txRow, setTxRow] = React.useState<{ id: string; row: number; amount: number; desc: string } | null>(null);
  const d = key === 'row' && txRow
    ? { ...DRAWERS.row, label: txRow.desc, value: txRow.amount, rows: [txRow.row], sources: [rowSrc(txRow.row, 1)] }
    : key ? DRAWERS[key] : null;
  const open = (k: Key) => { setKey(k); setTxRow(null); };
  return (
    <ScreenRoot privacy={privacy} lang={lang}>
      {(l, setL) => (
        <Shell nav="borrower" active="evidence" height={height} lang={l} onLang={setL}
          tour={tour && { step: 4, title: 'Evidence Map', caption: 'Click any figure to see the statement row or ledger photo behind it.' }}
          drawer={d && (
            <EvidenceDrawer inline label={d.label} value={d.value} provenance={d.provenance} provenanceSource={d.src} sources={d.sources} onClose={() => setKey(null)}>
              {d.view === 'statement'
                ? <StatementPageViewer key={(d.rows ?? []).join()} page={statementPage} highlights={d.rows ?? []} height={460} />
                : <LedgerPhotoViewer entries={ledger.entries} activeId="l2" height={460} />}
            </EvidenceDrawer>
          )}>
          <div className="cl-pagehead">
            <div>
              <h1 className="large-title">Evidence Map</h1>
              <p className="cl-pagehead__sub">Updated {formatDate(rina.lastUpdated)} · 16 weeks of bKash statements and ledger photos</p>
            </div>
            <StatusChip status="watch" />
          </div>

          <Card title="Coverage" subtitle="How much of weekly income the records actually show">
            <CoverageBar {...rina.coverage} from={rina.dataRange.from} to={rina.dataRange.to} weeks={rina.weeksOfRecords} />
          </Card>

          <div className="cl-grid cl-grid--4">
            <StatTile label="Reconciled income, last week" figure={<TracedFigure value={summary.reconciledLastWeek} provenance="observed" label="Reconciled income, week of 30 Nov" size="xl" active={key === 'reconciled'} onOpen={() => open('reconciled')} />} caption="Statement + ledger, duplicate removed" />
            <StatTile label="Average weekly income" figure={<TracedFigure value={summary.avgWeeklyIncome} provenance="observed" label="Average weekly income" size="xl" onOpen={() => open('reconciled')} />} caption={`Volatility ${summary.volatility}%`} />
            <StatTile label="Lean weeks" figure={<TracedFigure value={summary.leanWeeks} unit="weeks" provenance="observed" label="Lean weeks in 16" size="xl" />} caption="of 16 · below BDT 11,000" />
            <StatTile label="Existing instalment" figure={<TracedFigure value={existingInstalment} provenance="observed" label="Existing weekly instalment" size="xl" active={key === 'instalment'} onOpen={() => open('instalment')} />} caption="Weekly · NGO loan" />
          </div>

          <Card title="Weekly cash flow" subtitle="Inflows above the line, outflows below. Shaded weeks are lean."
            actions={<SegmentedControl size="sm" label="Period" value={period} onChange={setPeriod} options={[{ value: 'weekly', label: 'Weekly' }, { value: 'monthly', label: 'Monthly' }]} />}>
            <CashFlowChart data={period === 'weekly' ? weekly : monthly} obligations={period === 'weekly' ? existingInstalment : undefined} height={280} />
          </Card>

          <Card title="Week of 30 Nov" subtitle="Two sources, one duplicate confirmed by the officer">
            <dl className="cl-recon">
              <div><dt>Digital income records <ProvenanceTag kind="observed" compact /></dt><dd><TracedFigure value={6350} provenance="observed" label="Digital income records" active={key === 'digital'} onOpen={() => open('digital')} /></dd></div>
              <div><dt>Ledger income, photographed pages <ProvenanceTag kind="declared" compact /></dt><dd><TracedFigure value={5000} provenance="declared" label="Ledger income" active={key === 'ledger'} onOpen={() => open('ledger')} /></dd></div>
              <div><dt>Confirmed duplicate, same payment in both</dt><dd><TracedFigure value={-1500} provenance="observed" label="Confirmed duplicate" signed corrected onOpen={() => open('reconciled')} /></dd></div>
              <div className="is-total"><dt>Reconciled income estimate</dt><dd><TracedFigure value={9850} provenance="observed" label="Reconciled income estimate" size="lg" active={key === 'reconciled'} onOpen={() => open('reconciled')} /></dd></div>
            </dl>
          </Card>

          <Card pad={false} title="Transactions" subtitle="Category, confidence and the reason behind it. Officers can correct any row.">
            <TransactionTable rows={transactions} activeId={key === 'row' ? txRow?.id : undefined}
              onOpen={(t) => { setTxRow({ id: t.id, row: t.row, amount: t.direction === 'in' ? t.amount : -t.amount, desc: t.description }); setKey('row'); }} />
          </Card>
        </Shell>
      )}
    </ScreenRoot>
  );
}
