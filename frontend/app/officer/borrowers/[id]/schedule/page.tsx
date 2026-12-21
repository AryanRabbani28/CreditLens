'use client';
import * as React from 'react';
import { useParams } from 'next/navigation';
import { Check } from 'lucide-react';
import { cx, formatBDT, formatDate, T, useLang } from '@/components/creditlens/util';
import { Button, SegmentedControl, TextField } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { ScheduleCompare } from '@/components/creditlens/charts';
import { Banner } from '@/components/creditlens/feedback';
import { AskPanel } from '@/components/creditlens/ask';
import { Card } from '@/components/creditlens/screens/shared';
import { useDemo } from '@/components/app/Providers';
import { useSchedule } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { LoanTerms, ScheduleOption } from '@/lib/data/types';

const sameTotals = (a: ScheduleOption, b: ScheduleOption) =>
  (['principal', 'serviceCharge', 'totalRepayment', 'maturity'] as const).every((k) => a.totals[k] === b.totals[k]);

function LoanForm({ terms, onApply }: { terms: LoanTerms; onApply: (t: LoanTerms) => void }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const [principal, setPrincipal] = React.useState(String(terms.principal));
  const [charge, setCharge] = React.useState(String(terms.serviceCharge));
  const [tenor, setTenor] = React.useState(String(terms.tenorWeeks));
  const next = { principal: Number(principal), serviceCharge: Number(charge), tenorWeeks: Number(tenor) };
  // the server checks the tenor against lender policy; here only that the numbers are numbers
  const valid = principal.trim() !== '' && charge.trim() !== '' && tenor.trim() !== ''
    && next.principal > 0 && next.serviceCharge >= 0 && Number.isInteger(next.tenorWeeks) && next.tenorWeeks > 0;
  return (
    <form className="app-form" onSubmit={(e) => { e.preventDefault(); if (valid) onApply(next); }}>
      <div className="app-row">
        <TextField label={t('Principal', 'আসল')} suffix="BDT" inputMode="decimal" value={principal} onChange={(e) => setPrincipal(e.target.value)} />
        <TextField label={t('Service charge', 'সার্ভিস চার্জ')} suffix="BDT" inputMode="decimal" value={charge} onChange={(e) => setCharge(e.target.value)} />
        <TextField label={t('Tenor', 'মেয়াদ')} suffix={t('weeks', 'সপ্তাহ')} inputMode="numeric" value={tenor} onChange={(e) => setTenor(e.target.value)} />
      </div>
      <div><Button type="submit" variant="filled" disabled={!valid}>{t('Update schedule', 'সূচি হালনাগাদ করুন')}</Button></div>
    </form>
  );
}

export default function Schedule() {
  const { id } = useParams<{ id: string }>();
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const { loan: terms, setLoan: setTerms } = useDemo();
  const [show, setShow] = React.useState<'both' | 'rigid' | 'fitted'>('both');
  const q = useSchedule(id, terms);
  const s = q.data;

  const body = () => {
    if (q.isPending) {
      return (
        <div className="cl-skeleton-rows" role="status" aria-busy="true">
          <span className="cl-sr-only">{t('Loading schedule…', 'কিস্তির সূচি লোড হচ্ছে…')}</span>
          <span className="cl-skeleton" /><span className="cl-skeleton" /><span className="cl-skeleton" />
        </div>
      );
    }
    if (q.error) {
      const e = q.error;
      if (e instanceof ApiError && e.code === 'INSUFFICIENT_EVIDENCE') {
        const missing = Array.isArray(e.details?.missing) ? (e.details.missing as string[]) : [];
        return <Banner tone="info" title={e.message}>{missing.length > 0 && `${t('Missing', 'অনুপস্থিত')}: ${missing.join(' · ')}`}</Banner>;
      }
      if (e instanceof ApiError && e.code === 'VALIDATION_ERROR') {
        return <Banner tone="warning" title={t('Check the loan terms', 'ঋণের শর্ত যাচাই করুন')}>{e.message}</Banner>;
      }
      return (
        <Banner tone="critical" title={t("Couldn't load the schedule", 'কিস্তির সূচি লোড করা যায়নি')}
          action={<Button onClick={() => q.refetch()}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>
          {t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}
        </Banner>
      );
    }
    const { rigid, fitted } = s!;
    const options = fitted ? [rigid, fitted] : [rigid];
    // without a fitted schedule the chart shows the rigid one only
    const weeks = rigid.weeks.map((w, i) => ({ weekStart: w.weekStart, rigid: w.instalment, fitted: fitted?.weeks[i].instalment ?? w.instalment, capacityP25: w.capacityP25 }));
    return (
      <>
        {!s!.feasible && (
          <Banner tone="warning" title={t('No schedule avoids every pressure week', 'কোনো সূচি সব চাপের সপ্তাহ এড়াতে পারে না')}>
            {t(s!.message ?? '', 'ঋণদাতার সীমার মধ্যে এমন কোনো সূচি নেই যা চাপের সপ্তাহ এড়ায়। ঋণের পরিমাণ বা মেয়াদ পুনর্বিবেচনা করুন।')}
          </Banner>
        )}
        <ScheduleCompare weeks={weeks} show={fitted ? show : 'rigid'} height={260} />
        <div className="cl-table-wrap">
          <table className="cl-table cl-table--compact cl-sched">
            <thead><tr>
              <th scope="col">{t('Schedule', 'সূচি')}</th>
              <th scope="col" className="is-num">{t('Principal', 'আসল')}</th>
              <th scope="col" className="is-num">{t('Service charge', 'সার্ভিস চার্জ')}</th>
              <th scope="col" className="is-num">{t('Total repayment', 'মোট পরিশোধ')}</th>
              <th scope="col">{t('Maturity', 'মেয়াদপূর্তি')}</th>
              <th scope="col" className="is-num">{t('Pressure weeks', 'চাপের সপ্তাহ')}</th>
            </tr></thead>
            <tbody>
              {options.map((o) => (
                <tr key={o.kind} className={cx(o.kind === 'fitted' && 'is-reco')}>
                  <th scope="row">{o.kind === 'rigid' ? t('Rigid', 'সমান কিস্তি') : <>{t('Fitted', 'মানানসই')} <span className="cl-reco">{t('Recommended', 'সুপারিশকৃত')}</span></>}</th>
                  <td className="is-num">{formatBDT(o.totals.principal, { lang })}</td>
                  <td className="is-num">{formatBDT(o.totals.serviceCharge, { lang })}</td>
                  <td className="is-num">{formatBDT(o.totals.totalRepayment, { lang })}</td>
                  <td>{formatDate(o.totals.maturity, { lang })}</td>
                  <td className="is-num"><span className={cx('cl-count', o.pressureWeeks === 0 ? undefined : o.pressureWeeks > 1 ? 'is-critical' : 'is-warning')}>{o.pressureWeeks}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {fitted && sameTotals(rigid, fitted) && (
          <div className="cl-checkline"><Check size={16} strokeWidth={2.6} />{t('Total repayment and maturity unchanged', 'মোট পরিশোধ ও মেয়াদপূর্তি অপরিবর্তিত')}</div>
        )}
      </>
    );
  };

  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Schedule</T></h1>
          <p className="cl-pagehead__sub">
            {t('Rigid and fitted repayment schedules against cautious (P25) weekly capacity', 'সতর্ক (P25) সাপ্তাহিক সামর্থ্যের তুলনায় সমান ও মানানসই কিস্তির সূচি')}
            {s && ` · ${t('Lender policy', 'ঋণদাতার নীতি')} ${s.policyVersion}`}
          </p>
        </div>
      </div>
      <Card title={t('Loan terms', 'ঋণের শর্ত')} subtitle={t('First instalment is the Monday after today.', 'প্রথম কিস্তি আজকের পরের সোমবার।')}>
        <LoanForm terms={terms} onApply={setTerms} />
      </Card>
      <Card title={t('Repayment schedule', 'কিস্তির সূচি')}
        subtitle={t('Same loan, same total. Weekly capacity is that week’s P25 income minus expenses, existing instalments and the buffer.',
          'একই ঋণ, একই মোট। সাপ্তাহিক সামর্থ্য = সেই সপ্তাহের P25 আয় বাদ খরচ, চলমান কিস্তি ও নিরাপত্তা সঞ্চয়।')}
        actions={s?.fitted && <SegmentedControl size="sm" label={t('Schedules shown', 'দেখানো সূচি')} value={show} onChange={setShow}
          options={[{ value: 'both', label: t('Both', 'দুটোই') }, { value: 'rigid', label: t('Rigid', 'সমান কিস্তি') }, { value: 'fitted', label: t('Fitted', 'মানানসই') }]} />}>
        {body()}
      </Card>
      <Card title={t('Ask CreditLens', 'CreditLens-কে জিজ্ঞাসা করুন')}
        subtitle={t('Gemini reads the whole profile and answers your question; every number is checked against the CreditLens engine.', 'Gemini পুরো প্রোফাইল পড়ে আপনার প্রশ্নের উত্তর দেয়; প্রতিটি সংখ্যা CreditLens ইঞ্জিনের সাথে মিলিয়ে দেখা হয়।')}>
        <AskPanel borrowerId={id} loan={terms} />
      </Card>
      {s && (
        <GroupedList sections={[{ id: 'c', header: t('Lender limits applied', 'প্রয়োগকৃত ঋণদাতার সীমা'),
          footer: t('An estimate to support the officer, not a decision.', 'এটি কর্মকর্তার সহায়তার জন্য একটি অনুমান, সিদ্ধান্ত নয়।'),
          rows: s.constraints.map((c) => ({ id: c, title: c, accessory: 'check' as const, selected: true })) }]} />
      )}
    </>
  );
}
