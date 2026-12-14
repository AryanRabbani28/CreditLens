'use client';
import * as React from 'react';
import { Upload, FileCheck2, Tags, GitMerge, ListChecks } from 'lucide-react';
import { formatDate, T } from '@/components/creditlens/util';
import { AlertCard, Banner, ChangeSummary } from '@/components/creditlens/feedback';
import { EvidenceDrawer, StatementPageViewer } from '@/components/creditlens/evidence';
import { alert, changes, statementPage } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaGate } from '@/components/app/RinaOnly';
import { StepButton } from '@/components/app/StepButton';
import { useDemo } from '@/components/app/Providers';
import { rowSrc } from '@/lib/mock';

function Alerts() {
  const { newWeekUploaded: uploaded, setNewWeekUploaded } = useDemo();
  const [source, setSource] = React.useState(false);
  return (
    <>
      {source && (
        <EvidenceDrawer onClose={() => setSource(false)} label="Week of 30 Nov inflow" value={9850} provenance="inferred" provenanceSource="statement + ledger"
          sources={[rowSrc(0, 1), rowSrc(1, 2), rowSrc(5, 3)]}>
          <StatementPageViewer page={statementPage} highlights={[0, 1, 5]} height={460} />
        </EvidenceDrawer>
      )}
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Alerts</T></h1>
          <p className="cl-pagehead__sub">Records updated {formatDate('2026-12-04')} · rules run on every upload</p>
        </div>
        <StepButton idle={{ icon: Upload, label: 'Add new week' }} complete={uploaded} onDone={() => setNewWeekUploaded(true)}
          done={{ label: `${changes.length} changes found` }}
          steps={[
            { icon: FileCheck2, label: 'Statement read · 14 rows', tone: 'blue' },
            { icon: Tags, label: 'Transactions categorised', tone: 'purple' },
            { icon: GitMerge, label: 'Duplicate check', tone: 'teal' },
            { icon: ListChecks, label: 'Rules run', tone: 'indigo' },
          ]} />
      </div>
      {uploaded ? (
        <div className="cl-grid cl-grid--1-1">
          <Card title="New week uploaded" subtitle="2 pages · 14 rows · 7 Dec – 13 Dec 2026 · no balance warnings">
            <ChangeSummary lines={changes} />
          </Card>
          <AlertCard {...alert} onViewSource={() => setSource(true)} />
        </div>
      ) : (
        <Banner tone="neutral" title="No open alerts">Upload the next week of statements to run the checks for falling inflows, new recurring debt and missed instalments.</Banner>
      )}
    </>
  );
}

export default function Page() {
  return <RinaGate><Alerts /></RinaGate>;
}
