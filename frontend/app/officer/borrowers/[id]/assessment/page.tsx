'use client';
import * as React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Settings2 } from 'lucide-react';
import { formatDate, T } from '@/components/creditlens/util';
import { Button, Switch } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { AffordabilityWaterfall, ForecastFan } from '@/components/creditlens/charts';
import { EvidenceDrawer, StatementPageViewer, type EvidenceSource } from '@/components/creditlens/evidence';
import { Banner } from '@/components/creditlens/feedback';
import { affordability, forecast, statementPage, weekly, type WaterfallStep } from '@/components/creditlens/fixtures';
import { declarations, rowSrc } from '@/lib/mock';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaOnlyEmpty } from '@/components/app/RinaOnly';

const declared = (id: string): EvidenceSource => {
  const d = declarations.find((x) => x.id === id)!;
  return { id, kind: 'declaration', title: `${d.title}, ${d.detail}`, meta: 'Declared by borrower · 2 Dec 2026' };
};

/** True source behind each waterfall bar, so the drawer never calls a policy figure model output. */
function stepEvidence(step: WaterfallStep): { provenanceSource: string; sources: EvidenceSource[]; viewer?: React.ReactNode } {
  switch (step.key) {
    case 'business': return { provenanceSource: 'borrower', sources: [declared('d2')] };
    case 'other_income': return { provenanceSource: 'borrower', sources: [declared('d4')] };
    case 'household': return { provenanceSource: 'borrower', sources: [declared('d1')] };
    case 'instalments': return {
      provenanceSource: 'bKash statement',
      sources: [rowSrc(3, 1), { id: 'd3', kind: 'declaration', title: 'NGO loan, BDT 1,500 weekly, 18 weeks left', meta: 'Declared by borrower · 2 Dec 2026' }],
      viewer: <StatementPageViewer page={statementPage} highlights={[3]} height={460} />,
    };
    case 'buffer':
    case 'cap': return { provenanceSource: 'lender policy default-1', sources: [{ id: step.key, kind: 'policy', title: step.label, meta: step.note ?? 'Lender policy default-1' }] };
    default: return {
      provenanceSource: 'residual_quantile 0.1',
      sources: [{ id: step.key, kind: 'model', title: step.label, meta: `Inputs: ${step.note ?? step.label} · Assumptions: P25 = cautious estimate; lender policy default-1` }],
    };
  }
}

const Header = ({ onPolicy }: { onPolicy?: () => void }) => (
  <div className="cl-pagehead">
    <div>
      <h1 className="large-title"><T>Assessment</T></h1>
      <p className="cl-pagehead__sub">Forecast made {formatDate('2026-12-04')} · Lender policy default-1 · model residual_quantile 0.1</p>
    </div>
    {onPolicy && <Button variant="gray" icon={Settings2} onClick={onPolicy}>Policy settings</Button>}
  </div>
);

export default function Assessment() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [baseline, setBaseline] = React.useState(true);
  const [active, setActive] = React.useState<WaterfallStep | null>(null);
  const toPolicy = () => router.push('/officer/settings/policy');

  if (id === 'ayesha') {
    return (
      <>
        <Header />
        <Card title="Affordability" subtitle="Weekly budget, from cautious income to the largest safe instalment">
          <Banner tone="info" title="Insufficient evidence to estimate repayment capacity.">
            Missing: no household expense declaration · fewer than 8 weeks of records.
          </Banner>
        </Card>
      </>
    );
  }
  if (id !== 'rina') return <RinaOnlyEmpty />;
  return (
    <>
      {active && (() => {
        const ev = stepEvidence(active);
        return (
          <EvidenceDrawer onClose={() => setActive(null)} label={active.label} value={active.value} provenance={active.provenance} provenanceSource={ev.provenanceSource} sources={ev.sources}>
            {ev.viewer}
          </EvidenceDrawer>
        );
      })()}
      <Header onPolicy={toPolicy} />

      <Card title="Weekly income forecast" subtitle="Compared against a simple baseline so you can see the model earns its place."
        actions={<Switch label="Show baseline" checked={baseline} onChange={setBaseline} />}>
        <ForecastFan history={weekly.slice(-10).map((w) => ({ weekStart: w.weekStart, value: w.inflow }))} forecast={forecast} showBaseline={baseline} height={300} />
        <p className="cl-note">Weeks 13–52 are shown only as illustrative scenarios on the schedule, never as week-by-week predictions.</p>
      </Card>

      <div className="cl-grid cl-grid--2-1">
        <Card title="Affordability" subtitle="Weekly budget, from cautious income to the largest safe instalment">
          <AffordabilityWaterfall steps={affordability} activeKey={active?.key ?? 'recommended'} onOpen={setActive} />
        </Card>
        <GroupedList sections={[
          { id: 'a', header: 'Assumptions', rows: [
            { id: 'cov', title: 'Data coverage', value: '62% observed' },
            { id: 'hist', title: 'History length', value: '16 weeks' },
            { id: 'q', title: 'Quantile used', subtitle: 'P25 = cautious estimate', value: 'P25' },
            { id: 'buf', title: 'Safety buffer', value: '12.5%' },
            { id: 'cap', title: 'Policy cap', value: '15% of income' },
          ], footer: 'P25 and P50 are estimates, not guarantees. The officer makes the decision.' },
          { id: 'p', rows: [{ id: 'policy', title: 'Lender policy default-1', subtitle: 'Applies to assessments from 1 Dec', accessory: 'chevron', onClick: toPolicy }] },
        ]} />
      </div>
    </>
  );
}
