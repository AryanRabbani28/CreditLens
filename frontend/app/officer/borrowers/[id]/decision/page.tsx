'use client';
import * as React from 'react';
import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { Gavel, NotebookPen, Scale, ScrollText } from 'lucide-react';
import { formatBDT, T, useLang } from '@/components/creditlens/util';
import { Button, SegmentedControl, TextField } from '@/components/creditlens/core';
import { GroupedList, TracedFigure } from '@/components/creditlens/data';
import { Banner } from '@/components/creditlens/feedback';
import { Card } from '@/components/creditlens/screens/shared';
import { StepButton } from '@/components/app/StepButton';
import { SelectField } from '@/components/app/SelectField';
import { OFFICER, useDemo } from '@/components/app/Providers';
import { useAffordability, useCreateDecision, useSchedule } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { Outcome } from '@/lib/data/types';
import { REASONS } from '@/lib/mock';

type Kind = 'rigid' | 'fitted';

export default function Decision() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const { loan } = useDemo();
  const aff = useAffordability(id);
  const sched = useSchedule(id, loan);
  const save = useCreateDecision(id);

  const recValue = aff.data?.status === 'ok' ? aff.data.recommendedMaxInstalment : undefined;
  const s = sched.data;
  // same rule as the server: fitted when the fitter changed any week
  const recKind: Kind = s?.fitted?.weeks.some((w, i) => w.instalment !== s.rigid.weeks[i].instalment) ? 'fitted' : 'rigid';
  const recOption = s && (recKind === 'fitted' ? s.fitted! : s.rigid);

  const [outcome, setOutcome] = React.useState<Outcome>('approve');
  const [amount, setAmount] = React.useState(String(loan.principal));
  const [instalment, setInstalment] = React.useState('');
  const [kind, setKind] = React.useState<Kind>('fitted');
  const [code, setCode] = React.useState('');
  const [text, setText] = React.useState('');
  const [attempt, setAttempt] = React.useState(0); // remounts the step button after a failed save
  // an Approve above the recommended maximum is an override too: it needs a reason, as the server requires
  const aboveRecommendation = outcome === 'approve' && !!recValue && (loan.principal + loan.serviceCharge) / loan.tenorWeeks > recValue.value;
  const needsReason = outcome !== 'approve' || aboveRecommendation;
  const textShort = text.trim().length < 10;
  const finalOk = outcome !== 'modify' || (Number(amount) > 0 && Number(instalment) > 0);
  const valid = finalOk && (!needsReason || (!!code && !textShort));

  const submit = () => {
    if (!valid) return false;
    save.mutate({
      loan, outcome, officer: OFFICER,
      ...(outcome === 'modify' ? { final: { amount: Number(amount), instalment: Number(instalment), schedule: kind } } : {}),
      ...(needsReason ? { reasonCode: code, reasonText: text.trim() } : {}),
    }, { onError: () => setAttempt((n) => n + 1) });
  };
  const go = (p: string) => () => router.push(`/officer/borrowers/${id}/${p}`);

  const recommendation = () => {
    if (aff.isPending || sched.isPending) {
      return <div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">{t('Loading recommendation…', 'সুপারিশ লোড হচ্ছে…')}</span><span className="cl-skeleton" /><span className="cl-skeleton" /></div>;
    }
    const insufficient = aff.data?.status === 'insufficient_evidence'
      || (sched.error instanceof ApiError && sched.error.code === 'INSUFFICIENT_EVIDENCE');
    if (insufficient) {
      return (
        <Banner tone="info" title={t('No recommendation: insufficient evidence', 'কোনো সুপারিশ নেই: প্রমাণ অপর্যাপ্ত')}>
          {t('Approve needs an estimate. You can still Modify or Decline with a reason.', 'অনুমোদনের জন্য অনুমান দরকার। কারণসহ পরিবর্তন বা প্রত্যাখ্যান করা যায়।')}
        </Banner>
      );
    }
    if (aff.error || sched.error || !recValue || !recOption) {
      const e = sched.error;
      return (
        <Banner tone="critical" title={t("Couldn't load the recommendation", 'সুপারিশ লোড করা যায়নি')}
          action={<Button onClick={() => { aff.refetch(); sched.refetch(); }}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>
          {e instanceof ApiError && e.code === 'VALIDATION_ERROR' ? e.message : t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}
        </Banner>
      );
    }
    return (
      <div className="cl-grid cl-grid--4">
        <div><div className="cl-section-label">{t('Max weekly instalment', 'সর্বোচ্চ সাপ্তাহিক কিস্তি')}</div><TracedFigure value={recValue.value} provenance={recValue.provenance} label="Recommended maximum instalment" size="lg" onOpen={go('assessment')} /></div>
        <div><div className="cl-section-label">{t('Principal', 'আসল')}</div><TracedFigure value={loan.principal} provenance="declared" label="Principal" size="lg" onOpen={go('schedule')} /></div>
        <div><div className="cl-section-label">{t('Total repayment', 'মোট পরিশোধ')}</div><TracedFigure value={recOption.totals.totalRepayment} provenance="inferred" label="Total repayment" size="lg" onOpen={go('schedule')} /></div>
        <div><div className="cl-section-label">{t('Schedule', 'সূচি')}</div><span className="cl-strong">
          {recKind === 'fitted' ? t('Fitted', 'মানানসই') : t('Rigid', 'সমান কিস্তি')} · {recOption.pressureWeeks} {t(recOption.pressureWeeks === 1 ? 'pressure week' : 'pressure weeks', 'চাপের সপ্তাহ')}
        </span></div>
      </div>
    );
  };

  const outcomeLabel = { approve: t('Approve', 'অনুমোদন'), modify: t('Modify', 'পরিবর্তন'), decline: t('Decline', 'প্রত্যাখ্যান') };
  const saved = save.data;
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Decision</T></h1>
          <p className="cl-pagehead__sub">
            {t('Recommendation from the evidence. The officer decides.', 'প্রমাণভিত্তিক সুপারিশ। সিদ্ধান্ত নেন কর্মকর্তা।')}
            {' · '}{t('Loan', 'ঋণ')} {formatBDT(loan.principal, { lang })} + {formatBDT(loan.serviceCharge, { lang })}, {loan.tenorWeeks} {t('weeks', 'সপ্তাহ')}
          </p>
        </div>
      </div>

      <Card title={t('Recommendation', 'সুপারিশ')} subtitle={t('Sized to the cautious P25 estimate. Change the loan on the Schedule screen.', 'সতর্ক P25 অনুমান অনুযায়ী। ঋণের শর্ত বদলাতে কিস্তির সূচি দেখুন।')}>
        {recommendation()}
        <GroupedList variant="plain" sections={[{ id: 'l', rows: [
          { id: 'ev', title: t('Evidence Map', 'প্রমাণ মানচিত্র'), accessory: 'chevron', onClick: go('evidence') },
          { id: 'as', title: t('Assessment', 'মূল্যায়ন'), accessory: 'chevron', onClick: go('assessment') },
          { id: 'sc', title: t('Schedule', 'কিস্তির সূচি'), accessory: 'chevron', onClick: go('schedule') },
        ] }]} />
      </Card>

      <Card title={t('Decision', 'সিদ্ধান্ত')}>
        <form className="app-form" onSubmit={(e) => e.preventDefault()}>
          <SegmentedControl label={t('Decision', 'সিদ্ধান্ত')} value={outcome} onChange={setOutcome}
            options={(['approve', 'modify', 'decline'] as const).map((v) => ({ value: v, label: outcomeLabel[v] }))} />
          {outcome === 'modify' && (
            <>
              <div className="app-row">
                <TextField label={t('Amount', 'পরিমাণ')} suffix="BDT" inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} />
                <TextField label={t('Weekly instalment', 'সাপ্তাহিক কিস্তি')} suffix="BDT" inputMode="decimal" value={instalment} onChange={(e) => setInstalment(e.target.value)}
                  hint={recValue ? `${t('Recommended maximum', 'সুপারিশকৃত সর্বোচ্চ')} ${formatBDT(recValue.value, { lang })}` : undefined} />
              </div>
              <SegmentedControl label={t('Schedule', 'সূচি')} value={kind} onChange={setKind}
                options={[{ value: 'fitted', label: t('Fitted', 'মানানসই') }, { value: 'rigid', label: t('Rigid', 'সমান কিস্তি') }]} />
            </>
          )}
          {needsReason && (
            <>
              {aboveRecommendation && (
                <p className="app-note">{t('This approval is above the recommended maximum instalment, so it needs a reason.', 'এই অনুমোদন সুপারিশকৃত সর্বোচ্চ কিস্তির চেয়ে বেশি, তাই কারণ লিখতে হবে।')}</p>
              )}
              <SelectField label={t('Reason code', 'কারণের ধরন')} value={code} onChange={(e) => setCode(e.target.value)}>
                <option value="">{t('Choose a reason', 'একটি কারণ বেছে নিন')}</option>
                {REASONS.map((r) => <option key={r.code} value={r.code}>{r.en} · {r.bn}</option>)}
              </SelectField>
              <TextField label={t('Reason', 'কারণ')} hint={t('At least 10 characters', 'অন্তত ১০ অক্ষর')} maxLength={500} value={text} onChange={(e) => setText(e.target.value)}
                error={text && textShort ? t('Write at least 10 characters.', 'অন্তত ১০ অক্ষর লিখুন।') : undefined} />
            </>
          )}
          <div>
            <StepButton key={attempt} type="submit" variant={outcome === 'decline' ? 'destructive' : 'filled'} disabled={!valid || save.isPending} onStart={submit}
              idle={{ icon: Gavel, label: t('Record decision', 'সিদ্ধান্ত সংরক্ষণ করুন') }}
              done={{ label: outcome === 'approve' ? `${t('Approved', 'অনুমোদিত')} · ${formatBDT(Math.ceil((loan.principal + loan.serviceCharge) * 100 / loan.tenorWeeks) / 100, { lang })} ${t('weekly', 'সাপ্তাহিক')}`
                : outcome === 'modify' ? `${t('Modified', 'পরিবর্তিত')} · ${formatBDT(Number(amount) || 0, { lang })}` : outcomeLabel[outcome] }}
              steps={[
                ...(needsReason ? [{ icon: NotebookPen, label: t('Reason recorded', 'কারণ সংরক্ষিত'), tone: 'amber' as const }] : []),
                { icon: Scale, label: t('Checked against recommendation', 'সুপারিশের সঙ্গে মেলানো হয়েছে'), tone: 'blue' as const },
                { icon: ScrollText, label: t('Logged for override review', 'ওভাররাইড পর্যালোচনার জন্য লগ করা হয়েছে'), tone: 'purple' as const },
              ]} />
          </div>
          {save.error && (
            <Banner tone={save.error instanceof ApiError && save.error.status === 422 ? 'warning' : 'critical'} title={t("The decision wasn't saved", 'সিদ্ধান্ত সংরক্ষণ হয়নি')}>
              {save.error instanceof ApiError && save.error.status === 422 ? save.error.message : t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}
            </Banner>
          )}
          {saved && (
            <Banner tone="positive" title={t('Decision recorded', 'সিদ্ধান্ত সংরক্ষিত')} action={<Link href="/officer/overrides" className="cl-link">{t('Open the override log', 'ওভাররাইড লগ খুলুন')}</Link>}>
              {saved.isOverride ? t('It differs from the recommendation and is in the override log.', 'এটি সুপারিশ থেকে আলাদা এবং ওভাররাইড লগে আছে।')
                : t('It matches the recommendation and is in the decision log.', 'এটি সুপারিশের সঙ্গে মেলে এবং সিদ্ধান্তের লগে আছে।')}
            </Banner>
          )}
        </form>
      </Card>
      <p className="app-foot">{t('The officer makes this decision. CreditLens provides evidence and estimates.', 'এই সিদ্ধান্ত কর্মকর্তার। CreditLens প্রমাণ ও অনুমান দেয়।')}</p>
    </>
  );
}
