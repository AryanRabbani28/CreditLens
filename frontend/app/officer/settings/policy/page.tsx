'use client';
import * as React from 'react';
import { Button, TextField } from '@/components/creditlens/core';
import { Banner } from '@/components/creditlens/feedback';
import { formatDate, T, useLang } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { usePolicy, useSavePolicy } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { PolicyInput, PolicySettings } from '@/lib/data/types';

const toLatin = (s: string) => s.replace(/[০-৯]/g, (d) => String('০১২৩৪৫৬৭৮৯'.indexOf(d)));
// 0.125 -> "12.5"; toFixed drops float noise such as 0.15 * 100 = 15.000000000000002
const pct = (f: number) => String(Number((f * 100).toFixed(4)));

type F = 'capPct' | 'capAbs' | 'bufferPct' | 'minInstalment' | 'maxInstalment' | 'maxWeeklyShift' | 'tenorMin' | 'tenorMax';
type Kind = 'pct' | 'taka' | 'weeks';
const FIELDS: { k: F; kind: Kind; en: string; bn: string; sufEn: string; sufBn: string; optional?: boolean }[] = [
  { k: 'capPct', kind: 'pct', en: 'Policy cap (% of conservative income)', bn: 'নীতিগত সীমা (রক্ষণশীল আয়ের %)', sufEn: '% of income', sufBn: 'আয়ের %' },
  { k: 'capAbs', kind: 'taka', optional: true, en: 'Absolute cap (optional)', bn: 'সর্বোচ্চ অঙ্ক (ঐচ্ছিক)', sufEn: 'BDT', sufBn: 'টাকা' },
  { k: 'bufferPct', kind: 'pct', en: 'Safety buffer (% of income)', bn: 'নিরাপত্তা বাফার (আয়ের %)', sufEn: '% of income', sufBn: 'আয়ের %' },
  { k: 'minInstalment', kind: 'taka', en: 'Minimum instalment', bn: 'সর্বনিম্ন কিস্তি', sufEn: 'BDT', sufBn: 'টাকা' },
  { k: 'maxInstalment', kind: 'taka', en: 'Maximum instalment', bn: 'সর্বোচ্চ কিস্তি', sufEn: 'BDT', sufBn: 'টাকা' },
  { k: 'maxWeeklyShift', kind: 'taka', en: 'Maximum weekly shift', bn: 'সাপ্তাহিক সর্বোচ্চ পরিবর্তন', sufEn: 'BDT', sufBn: 'টাকা' },
  { k: 'tenorMin', kind: 'weeks', en: 'Shortest tenor', bn: 'সবচেয়ে কম মেয়াদ', sufEn: 'weeks', sufBn: 'সপ্তাহ' },
  { k: 'tenorMax', kind: 'weeks', en: 'Longest tenor', bn: 'সবচেয়ে বেশি মেয়াদ', sufEn: 'weeks', sufBn: 'সপ্তাহ' },
];

const init = (p: PolicySettings): Record<F, string> => ({
  capPct: pct(p.capPct), capAbs: p.capAbs === null ? '' : String(p.capAbs), bufferPct: pct(p.bufferPct),
  minInstalment: String(p.minInstalment), maxInstalment: String(p.maxInstalment), maxWeeklyShift: String(p.maxWeeklyShift),
  tenorMin: String(p.tenorMinWeeks), tenorMax: String(p.tenorMaxWeeks),
});

function PolicyForm({ policy }: { policy: PolicySettings }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const [v, setV] = React.useState(() => init(policy));
  const save = useSavePolicy();
  const err: Partial<Record<F, string>> = {};
  for (const { k, kind, optional } of FIELDS) {
    const s = v[k].trim();
    const n = Number(s);
    if (s === '') { if (!optional) err[k] = t('Enter a number.', 'একটি সংখ্যা লিখুন।'); }
    else if (!Number.isFinite(n)) err[k] = t('Enter a number.', 'একটি সংখ্যা লিখুন।');
    else if (n < 0) err[k] = t('Cannot be negative.', 'ঋণাত্মক হতে পারবে না।');
    else if (kind === 'pct' && n > 100) err[k] = t('Cannot be above 100%.', '১০০% এর বেশি হতে পারবে না।');
    else if (kind === 'weeks' && (!Number.isInteger(n) || n < 1)) err[k] = t('Enter a whole number of weeks, at least 1.', 'কমপক্ষে ১ এবং পূর্ণ সংখ্যায় সপ্তাহ লিখুন।');
    else if (kind === 'taka' && (!/^\d+(\.\d{1,2})?$/.test(s) || n >= 1e10)) err[k] = t('Use at most 2 decimal places and under 10,000,000,000.', 'দশমিকের পরে সর্বোচ্চ ২ ঘর এবং ১০,০০,০০,০০,০০০ এর কম লিখুন।');
  }
  if (!err.minInstalment && !err.maxInstalment && Number(v.minInstalment) > Number(v.maxInstalment)) err.minInstalment = t('Minimum cannot be above the maximum.', 'সর্বনিম্ন কিস্তি সর্বোচ্চের বেশি হতে পারবে না।');
  if (!err.tenorMin && !err.tenorMax && Number(v.tenorMin) > Number(v.tenorMax)) err.tenorMin = t('Shortest tenor cannot be above the longest.', 'সবচেয়ে কম মেয়াদ সবচেয়ে বেশির চেয়ে বড় হতে পারবে না।');
  const invalid = Object.keys(err).length > 0;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (invalid || save.isPending) return;
    const input: PolicyInput = {
      capPct: Number(v.capPct) / 100, capAbs: v.capAbs.trim() === '' ? null : Number(v.capAbs), bufferPct: Number(v.bufferPct) / 100,
      minInstalment: Number(v.minInstalment), maxInstalment: Number(v.maxInstalment), maxWeeklyShift: Number(v.maxWeeklyShift),
      tenorMinWeeks: Number(v.tenorMin), tenorMaxWeeks: Number(v.tenorMax),
    };
    save.mutate(input);
  };

  return (
    <Card
      title={`${t('Policy', 'নীতি')} ${policy.version}`}
      subtitle={policy.createdAt ? `${t('Saved', 'সংরক্ষিত')} ${formatDate(policy.createdAt, { lang })}` : t('Built-in defaults', 'ডিফল্ট নীতি')}
    >
      <form className="app-form" onSubmit={submit}>
        <div className="cl-grid cl-grid--4">
          {FIELDS.map(({ k, en, bn, sufEn, sufBn, kind, optional }) => (
            <TextField key={k} label={t(en, bn)} suffix={t(sufEn, sufBn)} inputMode={kind === 'weeks' ? 'numeric' : 'decimal'} value={v[k]} error={err[k]}
              hint={optional ? t('Leave blank for no absolute cap. Bangla digits are accepted.', 'ফাঁকা রাখলে কোনো সর্বোচ্চ অঙ্ক থাকবে না। বাংলা অঙ্ক চলবে।') : undefined}
              onChange={(e) => { setV({ ...v, [k]: toLatin(e.target.value) }); save.reset(); }} />
          ))}
        </div>
        <div>
          <Button type="submit" variant="filled" disabled={invalid || save.isPending}>
            {save.isPending ? t('Saving…', 'সংরক্ষণ হচ্ছে…') : t('Save policy', 'নীতি সংরক্ষণ করুন')}
          </Button>
        </div>
        {save.isSuccess && (
          <Banner tone="positive" title={t('Policy saved', 'নীতি সংরক্ষিত হয়েছে')}>
            {t(`Saved as policy ${save.data.version}. Applies to new assessments only; existing ones keep their policy.`,
              `নীতি ${save.data.version} হিসেবে সংরক্ষিত হয়েছে। শুধু নতুন মূল্যায়নে প্রযোজ্য; আগের মূল্যায়ন তাদের নীতিই রাখবে।`)}
          </Banner>
        )}
        {save.isError && (
          <Banner tone="critical" title={t("Couldn't save the policy", 'নীতি সংরক্ষণ করা যায়নি')}>
            {save.error instanceof ApiError && save.error.code === 'VALIDATION_ERROR'
              ? save.error.message
              : t('Something went wrong. Check your connection and try again.', 'কিছু সমস্যা হয়েছে। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।')}
          </Banner>
        )}
      </form>
    </Card>
  );
}

export default function Policy() {
  const lang = useLang();
  const { data, isPending, error, refetch } = usePolicy();
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Lender policy</T></h1>
          <p className="cl-pagehead__sub">{lang === 'bn' ? 'যে সীমাগুলো প্রতিটি সুপারিশ নির্ধারণ করে' : 'Limits that shape every recommendation'}</p>
        </div>
      </div>
      {isPending ? (
        <Card title={lang === 'bn' ? 'নীতি' : 'Policy'}>
          <div className="cl-skeleton-rows" role="status" aria-busy="true">
            <span className="cl-sr-only">{lang === 'bn' ? 'নীতি লোড হচ্ছে…' : 'Loading policy…'}</span>
            <span className="cl-skeleton" /><span className="cl-skeleton" /><span className="cl-skeleton" />
          </div>
        </Card>
      ) : error ? (
        <Banner tone="critical" title={lang === 'bn' ? 'নীতি লোড করা যায়নি' : "Couldn't load the policy"}
          action={<Button onClick={() => refetch()}>{lang === 'bn' ? 'আবার চেষ্টা করুন' : 'Try again'}</Button>}>
          {lang === 'bn' ? 'কিছু সমস্যা হয়েছে। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।' : 'Something went wrong. Check your connection and try again.'}
        </Banner>
      ) : (
        <PolicyForm policy={data} />
      )}
    </>
  );
}
