// /officer/borrowers/[id]/assessment + /schedule — Forecast, affordability waterfall and schedule (tour steps 6–7).
import * as React from 'react';
import { Check, Settings2 } from 'lucide-react';
import { cx, formatBDT, formatDate } from '../util';
import { Button, SegmentedControl, Switch } from '../core';
import { GroupedList } from '../data';
import { AffordabilityWaterfall, ForecastFan, ScheduleCompare } from '../charts';
import { Banner } from '../feedback';
import { affordability, forecast, schedule, weekly } from '../fixtures';
import { Card, ScreenProps, ScreenRoot, Shell } from './shared';

export interface AssessmentScreenProps extends ScreenProps {
  /** Show the insufficient-evidence state instead of the waterfall. */
  insufficient?: boolean;
}
export function AssessmentScreen({ lang, privacy = true, tour = true, height = 1560, insufficient = false }: AssessmentScreenProps) {
  const [baseline, setBaseline] = React.useState(true);
  const [show, setShow] = React.useState<'both' | 'rigid' | 'fitted'>('both');
  const [active, setActive] = React.useState<string | undefined>('recommended');
  return (
    <ScreenRoot privacy={privacy} lang={lang}>
      {(l, setL) => (
        <Shell nav="borrower" active="assessment" height={height} lang={l} onLang={setL}
          tour={tour && { step: 6, title: 'Forecast & affordability', caption: 'The cautious P25 estimate, not the median, drives the instalment. Every bar opens its evidence.' }}>
          <div className="cl-pagehead">
            <div>
              <h1 className="large-title">Assessment</h1>
              <p className="cl-pagehead__sub">Forecast made {formatDate('2026-12-04')} · Lender policy v3 · model quantile-lgbm 0.4</p>
            </div>
            <Button variant="gray" icon={Settings2}>Policy settings</Button>
          </div>

          <Card title="Weekly income forecast" subtitle="Compared against a simple baseline so you can see the model earns its place."
            actions={<Switch label="Show baseline" checked={baseline} onChange={setBaseline} />}>
            <ForecastFan history={weekly.slice(-10).map((w) => ({ weekStart: w.weekStart, value: w.inflow }))} forecast={forecast} showBaseline={baseline} height={300} />
            <p className="cl-note">Weeks 13–52 are shown only as illustrative scenarios on the schedule, never as week-by-week predictions.</p>
          </Card>

          <div className="cl-grid cl-grid--2-1">
            <Card title="Affordability" subtitle="Weekly budget, from cautious income to the largest safe instalment">
              {insufficient ? (
                <Banner tone="info" title="Insufficient evidence to estimate repayment capacity.">
                  Missing: no household expense declaration · fewer than 8 weeks of records.
                </Banner>
              ) : (
                <AffordabilityWaterfall steps={affordability} activeKey={active} onOpen={(s) => setActive(s.key)} />
              )}
            </Card>
            <GroupedList sections={[
              { id: 'a', header: 'Assumptions', rows: [
                { id: 'cov', title: 'Data coverage', value: '62% observed' },
                { id: 'hist', title: 'History length', value: '16 weeks' },
                { id: 'q', title: 'Quantile used', subtitle: 'P25 = cautious estimate', value: 'P25' },
                { id: 'buf', title: 'Safety buffer', value: '12.5%' },
                { id: 'cap', title: 'Policy cap', value: '15% of income' },
              ], footer: 'P25 and P50 are estimates, not guarantees. The officer makes the decision.' },
              { id: 'p', rows: [{ id: 'policy', title: 'Lender policy v3', subtitle: 'Applies to assessments from 1 Dec', accessory: 'chevron', onClick: () => {} }] },
            ]} />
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
            <div className="cl-checkline"><Check size={16} strokeWidth={2.6} />Total repayment unchanged · {schedule.constraints.slice(0, 3).join(' · ')}</div>
          </Card>
        </Shell>
      )}
    </ScreenRoot>
  );
}
