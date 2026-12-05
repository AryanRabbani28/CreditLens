'use client';
import * as React from 'react';
import { ProvenanceTag } from '@/components/creditlens/core';
import { TracedFigure } from '@/components/creditlens/data';
import { EvidenceDrawer, LedgerPhotoViewer, ReconcileMatch, StatementPageViewer } from '@/components/creditlens/evidence';
import { ledger, reconciliation, statementPage } from '@/components/creditlens/fixtures';
import { T } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaGate } from '@/components/app/RinaOnly';
import { reconSummary, rowSrc } from '@/lib/mock';

type State = 'pending' | 'confirmed' | 'rejected' | 'skipped';
const PROV = { digital: 'observed', ledger: 'declared', dup: 'observed', total: 'observed' } as const;

function Reconcile() {
  const [state, setState] = React.useState<State>('pending');
  const [view, setView] = React.useState<'row' | 'photo' | null>(null);
  const lines = reconSummary[state === 'skipped' ? 'pending' : state];
  const m = reconciliation.match;
  const openFor = (k: string) => setView(k === 'ledger' ? 'photo' : 'row');
  return (
    <>
      {view && (
        <EvidenceDrawer onClose={() => setView(null)}
          label={view === 'row' ? `Statement row ${m.digital.row + 1} · ${m.digital.desc}` : `Ledger entry ${m.ledger.entry} · ${m.ledger.note}`}
          value={1500} provenance={view === 'row' ? 'observed' : 'declared'} provenanceSource={view === 'row' ? 'bKash statement' : 'paper ledger'}
          sources={view === 'row' ? [rowSrc(m.digital.row, 1)] : [{ id: 'l2', n: m.ledger.entry, kind: 'ledger_entry', title: m.ledger.note, meta: `Photo 1 · entry ${m.ledger.entry} · 1 Dec`, amount: m.ledger.amount }]}>
          {view === 'row'
            ? <StatementPageViewer page={statementPage} highlights={[m.digital.row]} height={460} />
            : <LedgerPhotoViewer entries={ledger.entries} activeId="l2" height={460} />}
        </EvidenceDrawer>
      )}
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Reconciliation</T></h1>
          <p className="cl-pagehead__sub">1 possible duplicate between the statement and the ledger · nothing is merged automatically</p>
        </div>
      </div>

      <ReconcileMatch match={m} state={state} onDecide={setState} onUndo={() => setState('pending')}
        onOpenRow={() => setView('row')} onOpenPhoto={() => setView('photo')} />

      <Card title="Week of 30 Nov" subtitle="Reconciliation summary">
        <dl className="cl-recon">
          {lines.map((r) => {
            const k = r.key as keyof typeof PROV;
            return (
              <div key={r.key} className={r.key === 'total' ? 'is-total' : undefined}>
                <dt>{r.label} {k !== 'total' && k !== 'dup' && <ProvenanceTag kind={PROV[k]} compact />}</dt>
                <dd>{r.text ?? <TracedFigure value={r.value ?? 0} provenance={PROV[k]} label={r.label} signed={r.key === 'dup'} size={r.key === 'total' ? 'lg' : 'md'} onOpen={() => openFor(r.key)} />}</dd>
              </div>
            );
          })}
        </dl>
      </Card>
    </>
  );
}

export default function Page() {
  return <RinaGate><Reconcile /></RinaGate>;
}
