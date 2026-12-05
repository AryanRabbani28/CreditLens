'use client';
import * as React from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Gavel, NotebookPen, Scale, ScrollText } from 'lucide-react';
import { formatBDT, T } from '@/components/creditlens/util';
import { SegmentedControl, TextField } from '@/components/creditlens/core';
import { GroupedList, TracedFigure } from '@/components/creditlens/data';
import { Banner } from '@/components/creditlens/feedback';
import { affordability, schedule } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaGate } from '@/components/app/RinaOnly';
import { StepButton } from '@/components/app/StepButton';
import { SelectField } from '@/components/app/SelectField';
import { useDemo } from '@/components/app/Providers';
import { REASONS, type Outcome } from '@/lib/mock';

const recommended = affordability[affordability.length - 1].value;

function Decision() {
  const router = useRouter();
  const { decisions, addDecision } = useDemo();
  const [outcome, setOutcome] = React.useState<Outcome>('approve');
  const [amount, setAmount] = React.useState(String(schedule.fitted.principal));
  const [tenor, setTenor] = React.useState(String(schedule.weeks.length));
  const [code, setCode] = React.useState('');
  const [text, setText] = React.useState('');
  const [done, setDone] = React.useState(false);
  const needsReason = outcome !== 'approve';
  const textShort = text.trim().length < 10;
  const valid = !needsReason || (!!code && !textShort);
  const record = () => {
    addDecision({
      id: 'x' + (decisions.length + 1), date: '2026-12-04', borrowerId: 'rina', officer: 'Tania A.', outcome,
      recommendation: `Approve · ${formatBDT(recommended)} weekly · fitted`,
      reasonCode: needsReason ? code : undefined, reasonText: needsReason ? text.trim() : undefined,
    });
    setDone(true);
  };
  const go = (p: string) => () => router.push(`/officer/borrowers/rina/${p}`);
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Decision</T></h1>
          <p className="cl-pagehead__sub">Recommendation from the evidence. The officer decides.</p>
        </div>
      </div>

      <Card title="Recommendation" subtitle="Fitted schedule, sized to the cautious P25 estimate">
        <div className="cl-grid cl-grid--4">
          <div><div className="cl-section-label">Instalment</div><TracedFigure value={recommended} provenance="forecast" label="Recommended weekly instalment" size="lg" onOpen={go('assessment')} /></div>
          <div><div className="cl-section-label">Principal</div><TracedFigure value={schedule.fitted.principal} provenance="declared" label="Principal" size="lg" /></div>
          <div><div className="cl-section-label">Total repayment</div><TracedFigure value={schedule.fitted.totalRepayment} provenance="forecast" label="Total repayment" size="lg" onOpen={go('schedule')} /></div>
          <div><div className="cl-section-label">Schedule</div><span className="cl-strong">Fitted · {schedule.fitted.pressureWeeks} pressure week</span></div>
        </div>
        <GroupedList variant="plain" sections={[{ id: 'l', rows: [
          { id: 'ev', title: 'Evidence Map', accessory: 'chevron', onClick: go('evidence') },
          { id: 'as', title: 'Assessment', accessory: 'chevron', onClick: go('assessment') },
          { id: 'sc', title: 'Schedule', accessory: 'chevron', onClick: go('schedule') },
        ] }]} />
      </Card>

      <Card title="Decision">
        <form className="app-form" onSubmit={(e) => e.preventDefault()}>
          <SegmentedControl label="Decision" value={outcome} onChange={setOutcome} options={[{ value: 'approve', label: 'Approve' }, { value: 'modify', label: 'Modify' }, { value: 'decline', label: 'Decline' }]} />
          {outcome === 'modify' && (
            <div className="app-row">
              <TextField label="Amount" suffix="BDT" inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} />
              <TextField label="Tenor" suffix="weeks" inputMode="numeric" value={tenor} onChange={(e) => setTenor(e.target.value)} />
            </div>
          )}
          {needsReason && (
            <>
              <SelectField label="Reason code" value={code} onChange={(e) => setCode(e.target.value)}>
                <option value="">Choose a reason</option>
                {REASONS.map((r) => <option key={r.code} value={r.code}>{r.en} · {r.bn}</option>)}
              </SelectField>
              <TextField label="Reason" hint="At least 10 characters" value={text} onChange={(e) => setText(e.target.value)}
                error={text && textShort ? 'Write at least 10 characters.' : undefined} />
            </>
          )}
          <div>
            <StepButton type="submit" variant={outcome === 'decline' ? 'destructive' : 'filled'} disabled={!valid} onStart={() => valid} complete={done} onDone={record}
              idle={{ icon: Gavel, label: 'Record decision' }}
              done={{ label: outcome === 'approve' ? `Approved · ${formatBDT(recommended)} weekly` : outcome === 'modify' ? `Modified · ${formatBDT(Number(amount) || 0)}` : 'Declined' }}
              steps={[
                ...(needsReason ? [{ icon: NotebookPen, label: 'Reason recorded', tone: 'amber' as const }] : []),
                { icon: Scale, label: 'Checked against recommendation', tone: 'blue' as const },
                { icon: ScrollText, label: 'Logged for override review', tone: 'purple' as const },
              ]} />
          </div>
          {done && <Banner tone="positive" title="Decision recorded" action={<Link href="/officer/overrides" className="cl-link">Open the override log</Link>}>It now appears in the override log.</Banner>}
        </form>
      </Card>
      <p className="app-foot">The officer makes this decision. CreditLens provides evidence and estimates.</p>
    </>
  );
}

export default function Page() {
  return <RinaGate><Decision /></RinaGate>;
}
