'use client';
import * as React from 'react';
import { Check } from 'lucide-react';
import { cx, formatBDT, formatDate, T } from '@/components/creditlens/util';
import { SegmentedControl } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { ScheduleCompare } from '@/components/creditlens/charts';
import { schedule } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaGate } from '@/components/app/RinaOnly';

function Schedule() {
  const [show, setShow] = React.useState<'both' | 'rigid' | 'fitted'>('both');
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Schedule</T></h1>
          <p className="cl-pagehead__sub">Rigid and fitted repayment schedules against cautious (P25) capacity</p>
        </div>
      </div>
      <Card title="Repayment schedule" subtitle="Same loan, same total, fewer weeks where the instalment is above cautious capacity."
        actions={<SegmentedControl size="sm" label="Schedules shown" value={show} onChange={setShow} options={[{ value: 'both', label: 'Both' }, { value: 'rigid', label: 'Rigid' }, { value: 'fitted', label: 'Fitted' }]} />}>
        <ScheduleCompare weeks={schedule.weeks} show={show} height={260} />
        <div className="cl-table-wrap">
          <table className="cl-table cl-table--compact cl-sched">
            <thead><tr><th scope="col">Schedule</th><th scope="col" className="is-num">Principal</th><th scope="col" className="is-num">Service charge</th><th scope="col" className="is-num">Total repayment</th><th scope="col">Maturity</th><th scope="col" className="is-num">Pressure weeks</th></tr></thead>
            <tbody>
              {(['rigid', 'fitted'] as const).map((k) => {
                const s = schedule[k];
                return (
                  <tr key={k} className={cx(k === 'fitted' && 'is-reco')}>
                    <th scope="row">{k === 'rigid' ? 'Rigid' : <>Fitted <span className="cl-reco">Recommended</span></>}</th>
                    <td className="is-num">{formatBDT(s.principal)}</td>
                    <td className="is-num">{formatBDT(s.serviceCharge)}</td>
                    <td className="is-num">{formatBDT(s.totalRepayment)}</td>
                    <td>{formatDate(s.maturity)}</td>
                    <td className="is-num"><span className={cx('cl-count', s.pressureWeeks > 1 ? 'is-critical' : 'is-warning')}>{s.pressureWeeks}</span></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="cl-checkline"><Check size={16} strokeWidth={2.6} />Total repayment unchanged</div>
      </Card>
      <GroupedList sections={[{ id: 'c', header: 'Lender limits applied', rows: schedule.constraints.map((c) => ({ id: c, title: c, accessory: 'check' as const, selected: true })) }]} />
    </>
  );
}

export default function Page() {
  return <RinaGate><Schedule /></RinaGate>;
}
