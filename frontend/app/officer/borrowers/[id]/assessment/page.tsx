'use client';
import * as React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Settings2 } from 'lucide-react';
import { formatDate, T } from '@/components/creditlens/util';
import { Button, Switch } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { AffordabilityWaterfall, ForecastFan } from '@/components/creditlens/charts';
import { EvidenceDrawer } from '@/components/creditlens/evidence';
import { Banner } from '@/components/creditlens/feedback';
import { affordability, forecast, weekly, type WaterfallStep } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaOnlyEmpty } from '@/components/app/RinaOnly';

const Header = ({ onPolicy }: { onPolicy?: () => void }) => (
  <div className="cl-pagehead">
    <div>
      <h1 className="large-title"><T>Assessment</T></h1>
      <p className="cl-pagehead__sub">Forecast made {formatDate('2026-12-04')} · Lender policy v3 · model quantile-lgbm 0.4</p>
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
      {active && (
        <EvidenceDrawer onClose={() => setActive(null)} label={active.label} value={active.value} provenance={active.provenance} provenanceSource="quantile-lgbm 0.4"
          sources={[{ id: active.key, kind: 'model', title: active.label, meta: `Inputs: ${active.note ?? active.label} · Assumptions: P25 = cautious estimate; lender policy v3` }]} />
      )}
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
          { id: 'p', rows: [{ id: 'policy', title: 'Lender policy v3', subtitle: 'Applies to assessments from 1 Dec', accessory: 'chevron', onClick: toPolicy }] },
        ]} />
      </div>
    </>
  );
}
