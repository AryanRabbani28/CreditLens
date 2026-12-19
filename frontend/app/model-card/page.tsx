'use client';
import type * as React from 'react';
import { Toolbar } from '@/components/creditlens/chrome';
import { Button, SyntheticBadge } from '@/components/creditlens/core';
import { CalibrationChart } from '@/components/creditlens/charts';
import { Banner } from '@/components/creditlens/feedback';
import { formatBDT, formatDate, formatNumber, useLang, T, type Lang } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { useSetLang } from '@/components/app/Providers';
import { ModeSwitch } from '@/components/app/OfficerShell';
import { useModelCard } from '@/lib/data/hooks';
import type { ModelCard } from '@/lib/data/types';

type Text = { en: string; bn: string };
type ModelId = ModelCard['models'][number]['id'];

const MODELS: Record<ModelId, { name: Text; how: Text }> = {
  recent_median: {
    name: { en: 'Recent median', bn: 'সাম্প্রতিক মধ্যমা' },
    how: { en: 'The median of the last 8 weeks.', bn: 'গত ৮ সপ্তাহের মধ্যমা।' },
  },
  seasonal_naive_event: {
    name: { en: 'Event-aligned seasonal naive', bn: 'উৎসব-মিলানো মৌসুমি নাইভ' },
    how: { en: 'The same week around the previous Eid, Puja or winter, else the recent median.', bn: 'আগের ঈদ, পূজা বা শীতের একই সপ্তাহ; না থাকলে সাম্প্রতিক মধ্যমা।' },
  },
  residual_quantile_p50: {
    name: { en: 'Residual quantile, P50', bn: 'রেসিডুয়াল কোয়ান্টাইল, P50' },
    how: { en: 'P50 is the seasonal baseline itself; the model adds the P25–P75 band from the borrower’s own past misses.', bn: 'P50 মৌসুমি ভিত্তিই; মডেলটি ঋণগ্রহীতার নিজের আগের ভুল থেকে P25–P75 সীমা যোগ করে।' },
  },
};

const RULES: Record<ModelCard['pressure'][number]['rule'], Text> = {
  p25: { en: 'P25 forecast (used by CreditLens)', bn: 'P25 পূর্বাভাস (CreditLens যা ব্যবহার করে)' },
  recent_median: { en: 'Recent median (baseline)', bn: 'সাম্প্রতিক মধ্যমা (ভিত্তি)' },
};

const LIMITS: Text[] = [
  { en: 'Every forecast result here is measured on synthetic borrowers made by our own generator. It checks the engine, not real-world accuracy.', bn: 'এখানকার সব পূর্বাভাসের ফল আমাদের নিজের তৈরি কৃত্রিম ঋণগ্রহীতার উপর মাপা। এটি ইঞ্জিন যাচাই করে, বাস্তব নির্ভুলতা নয়।' },
  { en: 'Real evaluation needs consented bKash statements; none are labelled yet.', bn: 'বাস্তব মূল্যায়নের জন্য সম্মতিসহ বিকাশ স্টেটমেন্ট দরকার; এখনও কোনোটি লেবেল করা হয়নি।' },
  { en: 'The test simulates about a year per borrower; real borrowers bring about 16 weeks, so no annual seasonality is learned.', bn: 'পরীক্ষায় প্রতি ঋণগ্রহীতার প্রায় এক বছর ধরা হয়েছে; বাস্তবে প্রায় ১৬ সপ্তাহের রেকর্ড থাকে, তাই বার্ষিক মৌসুমি ধরন শেখা হয় না।' },
  { en: 'Cash earnings outside bKash are not observed; declared values carry the borrower’s own estimate.', bn: 'বিকাশের বাইরের নগদ আয় দেখা যায় না; ঘোষিত মান ঋণগ্রহীতার নিজের অনুমান।' },
  { en: 'The pressure-week test leaves out the lender’s safety buffer, so the product flags more weeks than shown here.', bn: 'চাপের সপ্তাহের পরীক্ষায় প্রতিষ্ঠানের নিরাপত্তা বাফার বাদ দেওয়া হয়েছে, তাই পণ্যটি এখানে দেখানোর চেয়ে বেশি সপ্তাহ চিহ্নিত করে।' },
];

const BUCKETS = ['1-4', '5-12'] as const;

const READERS: Record<NonNullable<ModelCard['ledgerReader']>['readers'][number]['model'], { name: Text; how: Text }> = {
  bangla_amounts: {
    name: { en: 'Whole-amount reader', bn: 'পুরো অঙ্ক পড়ার মডেল' },
    how: { en: 'Reads the whole boxed amount at once (CNN + BiLSTM, CTC), trained on synthetic amounts made from real handwritten digits.', bn: 'ঘরে থাকা পুরো অঙ্ক একবারে পড়ে (CNN + BiLSTM, CTC); আসল হাতে লেখা সংখ্যা দিয়ে তৈরি কৃত্রিম অঙ্কে প্রশিক্ষিত।' },
  },
  bangla_digits: {
    name: { en: 'Digit reader', bn: 'একক সংখ্যা পড়ার মডেল' },
    how: { en: 'Cuts the box into digits and reads each one (small CNN).', bn: 'ঘরটিকে আলাদা সংখ্যায় ভাগ করে প্রতিটি পড়ে (ছোট CNN)।' },
  },
};

export default function ModelCardPage() {
  const lang = useLang();
  const setLang = useSetLang();
  const t = (x: Text | string, bn?: string) => (typeof x === 'string' ? (lang === 'bn' && bn ? bn : x) : x[lang === 'bn' ? 'bn' : 'en']);
  const q = useModelCard();
  const measured = !!q.data?.evaluatedAt;
  const pending = <span className="cl-muted">{t('Evaluation pending', 'মূল্যায়ন বাকি')}</span>;
  const pct = (x: number | null) => (x === null ? '—' : `${formatNumber(Math.round(x * 100), lang)}%`);
  const n = (x: number) => formatNumber(x, lang);

  const body = () => {
    if (q.isPending) return <div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">{t('Loading the model card…', 'মডেল কার্ড লোড হচ্ছে…')}</span><span className="cl-skeleton" /><span className="cl-skeleton" /></div>;
    if (q.error) return <Banner tone="critical" title={t("Couldn't load the model card", 'মডেল কার্ড লোড করা যায়নি')} action={<Button onClick={() => q.refetch()}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>{q.error.message}</Banner>;
    const c = q.data;
    const mae = (model: string, b: string) => c.accuracy.find((a) => a.modelId === model && a.horizon === b)?.value;
    const seedCount = c.seeds ? c.seeds[1] - c.seeds[0] + 1 : 1;
    const best = Object.fromEntries(BUCKETS.map((b) => [b, Math.min(...c.accuracy.filter((a) => a.horizon === b).map((a) => a.value))]));
    return (
      <>
        {measured
          ? <Banner tone="warning" title={t('Synthetic evaluation: an engine check, not real-world accuracy', 'কৃত্রিম মূল্যায়ন: ইঞ্জিন যাচাই, বাস্তব নির্ভুলতা নয়')}>
              {t('The forecast is measured once on pre-registered synthetic seeds. Real accuracy needs consented statements.', 'পূর্বাভাস আগে থেকে নির্ধারিত কৃত্রিম সিডে একবার মাপা হয়েছে। বাস্তব নির্ভুলতার জন্য সম্মতিসহ স্টেটমেন্ট দরকার।')}
            </Banner>
          : <Banner tone="info" title={t('Evaluation pending', 'মূল্যায়ন বাকি')}>{t('No result on this page is a measurement yet.', 'এই পাতার কোনো ফল এখনও মাপা হয়নি।')}</Banner>}

        <Card title={t('What we forecast', 'আমরা কী পূর্বাভাস দিই')}>
          <p className="app-note">{t('Weekly business income, 1–12 weeks ahead. Weeks 13–52 appear only as illustrative scenarios.', 'সাপ্তাহিক ব্যবসার আয়, ১–১২ সপ্তাহ সামনে। ১৩–৫২ সপ্তাহ শুধু উদাহরণ হিসেবে দেখানো হয়।')}</p>
        </Card>

        <Card title={t('Data', 'ডেটা')} actions={<SyntheticBadge variant="synthetic" />}>
          <ul className="app-list">
            <li>{measured && c.seeds && c.dataStart && c.dataEnd
              ? t(`${n(c.borrowers)} synthetic borrowers (${n(c.borrowers / seedCount)} for each of ${n(seedCount)} pre-registered seeds), ${n(c.weeks)} borrower-weeks from ${formatDate(c.dataStart)} to ${formatDate(c.dataEnd)}.`,
                  `${n(c.borrowers)} জন কৃত্রিম ঋণগ্রহীতা (আগে থেকে নির্ধারিত ${n(seedCount)}টি সিডের প্রতিটিতে ${n(c.borrowers / seedCount)} জন), ${formatDate(c.dataStart, { lang })} থেকে ${formatDate(c.dataEnd, { lang })} পর্যন্ত ${n(c.weeks)} ঋণগ্রহীতা-সপ্তাহ।`)
              : <>{t('Synthetic borrowers only.', 'শুধু কৃত্রিম ঋণগ্রহীতা।')} {pending}</>}</li>
            <li>{t('Share of real data: none.', 'বাস্তব ডেটার অংশ: নেই।')}</li>
            <li>{t('Held-out weeks: rolling origin. Each forecast sees only the weeks before it, from week 8 on.', 'যাচাইয়ের সপ্তাহ: রোলিং অরিজিন। প্রতিটি পূর্বাভাস ৮ম সপ্তাহ থেকে শুধু তার আগের সপ্তাহগুলো দেখে।')}{measured && ` ${t(`${n(c.forecastPoints)} forecast points.`, `${n(c.forecastPoints)}টি পূর্বাভাস বিন্দু।`)}`}</li>
          </ul>
        </Card>

        <Card title={t('Models compared', 'তুলনা করা মডেল')}>
          <ul className="app-list">
            {c.models.map((m) => (
              <li key={m.id}><b>{m.kind === 'baseline' ? t('Baseline', 'ভিত্তি') : t('Quantile model', 'কোয়ান্টাইল মডেল')}:</b> {t(MODELS[m.id].name)}{m.version ? ` (${t('version', 'সংস্করণ')} ${m.version})` : ''}. {t(MODELS[m.id].how)}</li>
            ))}
          </ul>
        </Card>

        <Card pad={false} title={t('Accuracy', 'নির্ভুলতা')} subtitle={t('Mean absolute error of weekly business income, BDT. Lower is better.', 'সাপ্তাহিক ব্যবসার আয়ের গড় পরম ভুল, টাকা। কম হলে ভালো।')}>
          <div className="cl-table-wrap">
            <table className="cl-table">
              <thead><tr><th scope="col">{t('Model', 'মডেল')}</th><th scope="col">{t('Weeks 1–4', 'সপ্তাহ ১–৪')}</th><th scope="col">{t('Weeks 5–12', 'সপ্তাহ ৫–১২')}</th></tr></thead>
              <tbody>
                {c.models.map((m) => (
                  <tr key={m.id}>
                    <th scope="row">{t(MODELS[m.id].name)}</th>
                    {BUCKETS.map((b) => {
                      const v = mae(m.id, b);
                      if (v === undefined) return <td key={b}>{pending}</td>;
                      return <td key={b} className="cl-num">{v === best[b] ? <b>{formatBDT(v, { lang })} <span className="cl-muted">({t('lowest', 'সবচেয়ে কম')})</span></b> : formatBDT(v, { lang })}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card title={t('Calibration', 'ক্যালিব্রেশন')} subtitle={t('Share of held-out weeks with actual income above each quantile, against the target.', 'প্রতিটি কোয়ান্টাইলের উপরে প্রকৃত আয় ছিল এমন সপ্তাহের অংশ, লক্ষ্যের তুলনায়।')}>
          {measured
            ? <CalibrationChart rows={c.calibration.map((r) => ({ quantile: r.quantile.toUpperCase(), target: Math.round(r.target * 100), observed: Math.round(r.observed * 100) }))} />
            : <p className="app-note">{pending}</p>}
        </Card>

        <Card pad={false} title={t('Repayment-pressure weeks', 'কিস্তি দেওয়ার চাপের সপ্তাহ')}
          subtitle={t('A pressure week is one whose cash after business costs, household spending and the existing instalment fell below zero. A rule flags it when its income forecast is below the recent weekly deductions.',
            'চাপের সপ্তাহ মানে যে সপ্তাহে ব্যবসার খরচ, সংসারের খরচ ও চলমান কিস্তির পরে নগদ শূন্যের নিচে নেমেছে। পূর্বাভাসিত আয় সাম্প্রতিক সাপ্তাহিক খরচের চেয়ে কম হলে নিয়মটি সপ্তাহটি চিহ্নিত করে।')}>
          {c.pressure.length === 0 ? <p className="app-note">{pending}</p> : (
            <div className="cl-table-wrap">
              <table className="cl-table">
                <thead><tr>
                  <th scope="col">{t('Rule', 'নিয়ম')}</th><th scope="col">{t('Weeks ahead', 'কত সপ্তাহ সামনে')}</th>
                  <th scope="col">{t('Caught (recall)', 'ধরা পড়েছে (রিকল)')}</th>
                  <th scope="col">{t('Correct flags (precision)', 'সঠিক চিহ্ন (প্রিসিশন)')}</th>
                </tr></thead>
                <tbody>
                  {c.pressure.map((p) => (
                    <tr key={p.rule + p.horizon}>
                      <th scope="row">{t(RULES[p.rule])}</th>
                      <td>{p.horizon === '1-4' ? t('1–4', '১–৪') : t('5–12', '৫–১২')}</td>
                      <td className="cl-num">{pct(p.recall)}<br /><small className="cl-muted">{t(`of ${n(p.pressureWeeks)} pressure weeks`, `${n(p.pressureWeeks)}টি চাপের সপ্তাহের মধ্যে`)}</small></td>
                      <td className="cl-num">{pct(p.precision)}<br /><small className="cl-muted">{t(`of ${n(p.flaggedWeeks)} flags`, `${n(p.flaggedWeeks)}টি চিহ্নের মধ্যে`)}</small></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        {c.ledgerReader && <LedgerReaderCard r={c.ledgerReader} t={t} n={n} pending={pending} lang={lang} />}

        <Card title={t('Known limits', 'জানা সীমাবদ্ধতা')}>
          <ul className="app-list">{LIMITS.map((l) => <li key={l.en}>{t(l)}</li>)}</ul>
        </Card>

        <Card title={t('Last evaluated', 'শেষ মূল্যায়ন')}>
          {measured
            ? <p className="app-note">
                {formatDate(c.evaluatedAt!, { lang })} · {t('engine commit', 'ইঞ্জিন কমিট')} <code>{c.commit}</code>
                {c.engineClean === false && ` · ${t('engine had uncommitted changes at the run', 'মূল্যায়নের সময় ইঞ্জিনে অসংরক্ষিত পরিবর্তন ছিল')}`}
              </p>
            : <p className="app-note">{pending}</p>}
        </Card>
      </>
    );
  };

  return (
    <>
      <Toolbar synthetic lang={lang} onLangChange={setLang} title={<ModeSwitch />} />
      <main className="app-page">
        <div className="cl-pagehead">
          <div>
            <h1 className="large-title"><T>Model card</T></h1>
            <p className="cl-pagehead__sub">{t('How the forecast and the ledger reader are built and checked', 'পূর্বাভাস ও খাতা-পড়ার মডেল কীভাবে তৈরি ও যাচাই করা হয়')}</p>
          </div>
          <SyntheticBadge variant="synthetic" />
        </div>
        {body()}
      </main>
    </>
  );
}

type T2 = (x: Text | string, bn?: string) => string;

/** Halkhata reader results: dataset scores in unseen handwriting, and the small team-written photo test. */
function LedgerReaderCard({ r, t, n, pending, lang }: { r: NonNullable<ModelCard['ledgerReader']>; t: T2; n: (x: number) => string; pending: React.ReactNode; lang: Lang }) {
  const pct = (x: number) => `${formatNumber(Math.round(x * 1000) / 10, lang)}%`;
  const measured = !!r.evaluatedAt;
  return (
    <Card title={t('Halkhata reader', 'হালখাতা পড়ার মডেল')}
      subtitle={t('Reads one handwritten amount inside a box the officer draws on a ledger photo. It only proposes a number: the officer confirms or edits every line, and the entry stays declared.',
        'কর্মকর্তা খাতার ছবিতে যে ঘর আঁকেন, তার ভেতরের একটি হাতে লেখা অঙ্ক পড়ে। মডেল শুধু একটি সংখ্যা প্রস্তাব করে: প্রতিটি লাইন কর্মকর্তা নিশ্চিত বা সংশোধন করেন, এবং লাইনটি ঘোষিত থাকে।')}>
      <div className="cl-table-wrap">
        <table className="cl-table">
          <thead><tr>
            <th scope="col">{t('Reader', 'মডেল')}</th>
            <th scope="col">{t('Dataset test', 'ডেটাসেট পরীক্ষা')}</th>
            <th scope="col">{t('Team-written amounts, exact', 'দলের লেখা অঙ্ক, হুবহু')}</th>
            <th scope="col">{t('Confident and right', 'নিশ্চিত ও সঠিক')}</th>
          </tr></thead>
          <tbody>
            {r.readers.map((m) => (
              <tr key={m.model}>
                <th scope="row">{t(READERS[m.model].name)} <span className="cl-muted">({m.inUse ? t('in use', 'ব্যবহৃত') : t('fallback', 'বিকল্প')})</span></th>
                <td className="cl-num">{pct(m.test)}<br /><small className="cl-muted">{m.testUnit === 'amount' ? t('synthetic amounts, unseen writers', 'কৃত্রিম অঙ্ক, অদেখা লেখক') : t('single digits, unseen writers', 'একক সংখ্যা, অদেখা লেখক')}</small></td>
                <td className="cl-num">{measured && m.realExact !== null ? t(`${n(m.realExact)} of ${n(r.amounts)}`, `${n(r.amounts)}টির মধ্যে ${n(m.realExact)}টি`) : pending}</td>
                <td className="cl-num">{measured && m.realConfident !== null && m.realConfidentRight !== null
                  ? <>{t(`${n(m.realConfidentRight)} of ${n(m.realConfident)}`, `${n(m.realConfident)}টির মধ্যে ${n(m.realConfidentRight)}টি`)}<br /><small className="cl-muted">{t('confidence 75% or more', 'নিশ্চয়তা ৭৫% বা বেশি')}</small></>
                  : pending}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="app-list">
        {r.readers.map((m) => <li key={m.model}><b>{t(READERS[m.model].name)}:</b> {t(READERS[m.model].how)}</li>)}
        <li>{measured
          ? t(`Team-written test: ${n(r.amounts)} amounts on ${n(r.pages)} phone photos of handwritten ledger pages, measured ${formatDate(r.evaluatedAt!)}. Real handwriting, but a small sample from our own team, not a benchmark, and we looked at these photos while designing the synthetic training data.`,
              `দলের হাতে লেখা পরীক্ষা: হাতে লেখা খাতার ${n(r.pages)}টি ফোন-ছবিতে ${n(r.amounts)}টি অঙ্ক, মাপা হয়েছে ${formatDate(r.evaluatedAt!, { lang })}। আসল হাতের লেখা, তবে আমাদের দলেরই ছোট নমুনা, কোনো মানদণ্ড নয়; আর কৃত্রিম প্রশিক্ষণ-ডেটা বানানোর সময় আমরা এই ছবিগুলো দেখেছি।`)
          : <>{t('Test on real handwritten ledger photos:', 'আসল হাতে লেখা খাতার ছবিতে পরীক্ষা:')} {pending}</>}</li>
        <li>{t('Dataset tests use BanglaLekha-Isolated handwriting (CC BY 4.0) by writers kept out of training. The whole-amount test is on synthetic amounts made from it, not on real ledger photos.',
          'ডেটাসেট পরীক্ষায় BanglaLekha-Isolated (CC BY 4.0)-এর সেই লেখকদের লেখা ব্যবহার হয়েছে যাদের প্রশিক্ষণে রাখা হয়নি। পুরো অঙ্কের পরীক্ষা তা দিয়ে বানানো কৃত্রিম অঙ্কে, আসল খাতার ছবিতে নয়।')}</li>
        <li>{t('Formats: trained only on Bangla digits ০–৯, with or without commas (২,৪১৫ or ১,২৩,৪৫৬). Not trained on English digits, the ৳ sign, “/-” or “টাকা”, amounts in words, or crossed-out numbers. Box only the digits, or type the amount.',
          'লেখার ধরন: শুধু বাংলা সংখ্যা ০–৯ দিয়ে প্রশিক্ষিত, কমাসহ বা কমা ছাড়া (২,৪১৫ বা ১,২৩,৪৫৬)। ইংরেজি সংখ্যা, ৳ চিহ্ন, “/-” বা “টাকা”, কথায় লেখা অঙ্ক বা কাটাকুটি করা সংখ্যায় প্রশিক্ষিত নয়। ঘরে শুধু সংখ্যাগুলো রাখুন, অথবা পরিমাণ নিজে লিখুন।')}</li>
        <li>{t('Decimals are not supported: a dot is read as a thousands separator, so ১২.৫০ can come back as ১২৫০, sometimes with high confidence. Check any amount with paisa yourself.',
          'দশমিক সমর্থিত নয়: বিন্দুকে হাজারের বিভাজক ধরা হয়, তাই ১২.৫০ পড়া হতে পারে ১২৫০, কখনও বেশি নিশ্চয়তা নিয়েও। পয়সাসহ যেকোনো পরিমাণ নিজে যাচাই করুন।')}</li>
      </ul>
    </Card>
  );
}
