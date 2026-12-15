'use client';
import * as React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Settings2 } from 'lucide-react';
import { formatBDT, formatDate, T, useLang } from '@/components/creditlens/util';
import { Button, Switch } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { AffordabilityWaterfall, ForecastFan } from '@/components/creditlens/charts';
import { EvidenceDrawer, type EvidenceSource } from '@/components/creditlens/evidence';
import { Banner } from '@/components/creditlens/feedback';
import type { WaterfallStep } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { useAffordability, useDeclarations, useForecast, usePolicy } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { AffordabilityStep, Declaration } from '@/lib/data/types';

const LABEL_BN: Record<string, string> = {
  income: 'ব্যবসার সতর্ক আয় অনুমান (P25)',
  other_income: 'পরিবারের অন্যান্য আয়',
  remittances: 'নিয়মিত রেমিট্যান্স',
  business: 'ব্যবসার খরচ',
  household: 'সংসারের খরচ',
  instalments: 'চলমান কিস্তি',
  buffer: 'নিরাপত্তা সঞ্চয়',
  remaining: 'অবশিষ্ট সামর্থ্য',
  cap: 'প্রতিষ্ঠানের সীমা',
  recommended: 'সুপারিশকৃত সর্বোচ্চ কিস্তি',
};

const DECL_KIND: Record<Declaration['kind'], string> = {
  household_expense: 'Household expenses',
  business_expense: 'Business expenses',
  obligation: 'Existing loan',
  other_income: 'Other household income',
};

/** Real sources behind one waterfall bar, so the drawer never calls a policy figure model output. */
function stepEvidence(step: AffordabilityStep, declarations: Declaration[], policyVersion: string): { provenanceSource: string; sources: EvidenceSource[] } {
  const refs = step.value.refs;
  const sources: EvidenceSource[] = refs.map((r, i): EvidenceSource => {
    const id = `${step.key}-${i}`;
    switch (r.kind) {
      case 'statement_row':
        return { id, kind: 'statement_row', title: 'bKash statement row', meta: `Statement p.${r.page} · row ${r.rowIndex + 1}` };
      case 'declaration': {
        const d = declarations.find((x) => x.id === r.declarationId);
        const kind = d && (d.kind === 'obligation' && d.lender ? `Existing loan (${d.lender})` : DECL_KIND[d.kind]);
        return {
          id, kind: 'declaration',
          title: d ? `${kind}, ${formatBDT(d.amount)} ${d.frequency}` : 'Declaration',
          meta: `Declared by ${r.declaredBy} · ${formatDate(r.declaredAt)}`,
        };
      }
      case 'model':
        return { id, kind: 'model', title: `${r.modelId} ${r.version}${r.quantile ? ' · ' + r.quantile.toUpperCase() : ''}`, meta: r.assumptions.join('; ') };
      default:
        return { id, kind: 'ledger_entry', title: 'Ledger entry', meta: 'Declared in the paper ledger' };
    }
  });
  if (!sources.length) sources.push({ id: step.key, kind: 'policy', title: step.label, meta: step.note ?? `Lender policy ${policyVersion}` });
  const model = refs.find((r) => r.kind === 'model');
  const provenanceSource = refs.some((r) => r.kind === 'statement_row') ? 'bKash statement'
    : refs.some((r) => r.kind === 'declaration') ? 'borrower'
    : model ? `${model.modelId} ${model.version}`
    : `lender policy ${policyVersion}`;
  return { provenanceSource, sources };
}

const Skeleton = ({ label }: { label: string }) => (
  <div className="cl-skeleton-rows" role="status" aria-busy="true">
    <span className="cl-sr-only">{label}</span>
    <span className="cl-skeleton" /><span className="cl-skeleton" /><span className="cl-skeleton" />
  </div>
);

export default function Assessment() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const [baseline, setBaseline] = React.useState(true);
  const [activeKey, setActiveKey] = React.useState<string | null>(null);
  const toPolicy = () => router.push('/officer/settings/policy');

  const fc = useForecast(id);
  const aff = useAffordability(id);
  const policy = usePolicy();
  const decl = useDeclarations(id);

  const forecast = fc.data;
  const affordability = aff.data;
  const policyVersion = affordability?.policyVersion ?? policy.data?.version;
  const subtitle = [forecast && `Model ${forecast.model.id} ${forecast.model.version}`, policyVersion && `Lender policy ${policyVersion}`].filter(Boolean).join(' · ');

  const retry = (refetch: () => unknown) => <Button onClick={() => refetch()}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>;

  const forecastBody = () => {
    if (fc.isPending) return <Skeleton label={t('Loading forecast…', 'পূর্বাভাস লোড হচ্ছে…')} />;
    if (fc.error) {
      const e = fc.error;
      if (e instanceof ApiError && e.code === 'INSUFFICIENT_EVIDENCE') {
        const missing = Array.isArray(e.details?.missing) ? (e.details.missing as string[]) : [];
        return (
          <Banner tone="info" title={e.message}>
            {missing.length > 0 && `${t('Missing', 'অনুপস্থিত')}: ${missing.join(' · ')}`}
          </Banner>
        );
      }
      return (
        <Banner tone="critical" title={t("Couldn't load the forecast", 'পূর্বাভাস লোড করা যায়নি')} action={retry(fc.refetch)}>
          {t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}
        </Banner>
      );
    }
    return (
      <>
        <ForecastFan history={forecast!.history} forecast={forecast!.points} showBaseline={baseline} height={300} />
        <p className="cl-note">{t('Weeks 13–52 are shown only as illustrative scenarios on the schedule, never as week-by-week predictions.', '১৩–৫২ সপ্তাহ শুধু কিস্তির সূচিতে উদাহরণমূলক দৃশ্যকল্প হিসেবে দেখানো হয়, সপ্তাহভিত্তিক পূর্বাভাস হিসেবে নয়।')}</p>
      </>
    );
  };

  const steps: WaterfallStep[] = (affordability?.steps ?? []).map((s) => ({
    key: s.key, label: s.label, labelBn: LABEL_BN[s.key] ?? s.label,
    value: s.value.value, kind: s.kind, provenance: s.value.provenance, note: s.note,
  }));
  const activeStep = affordability?.steps?.find((s) => s.key === activeKey);

  const affordBody = () => {
    if (aff.isPending) return <Skeleton label={t('Loading affordability…', 'সামর্থ্যের হিসাব লোড হচ্ছে…')} />;
    if (aff.error) {
      return (
        <Banner tone="critical" title={t("Couldn't load affordability", 'সামর্থ্যের হিসাব লোড করা যায়নি')} action={retry(aff.refetch)}>
          {t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}
        </Banner>
      );
    }
    if (affordability!.status === 'insufficient_evidence') {
      return (
        <Banner tone="info" title={affordability!.message}>
          {t('Missing', 'অনুপস্থিত')}: {(affordability!.missing ?? []).join(' · ')}
        </Banner>
      );
    }
    return <AffordabilityWaterfall steps={steps} activeKey={activeKey ?? 'recommended'} onOpen={(s) => setActiveKey(s.key)} />;
  };

  const p = policy.data;
  const pct = (x: number) => `${+(x * 100).toFixed(1)}%`;
  const rows = [
    ...(forecast ? [{ id: 'hist', title: 'History length', value: `${forecast.historyWeeks} ${t('weeks', 'সপ্তাহ')}` }] : []),
    { id: 'q', title: 'Quantile used', subtitle: 'P25 = cautious estimate', value: 'P25' },
    ...(p ? [
      { id: 'buf', title: 'Safety buffer', value: pct(p.bufferPct) },
      { id: 'cap', title: 'Policy cap', value: `${pct(p.capPct)} ${t('of income', 'আয়ের')}${p.capAbs ? ` ${t('or', 'বা')} ${formatBDT(p.capAbs, { lang })}` : ''}` },
    ] : []),
  ];

  return (
    <>
      {activeStep && affordability && (() => {
        const ev = stepEvidence(activeStep, decl.data ?? [], affordability.policyVersion);
        return (
          // ponytail: the statement page viewer returns as a child once GET /documents/{id}/pages/{n} exists.
          <EvidenceDrawer onClose={() => setActiveKey(null)} label={activeStep.label} value={activeStep.value.value} provenance={activeStep.value.provenance} provenanceSource={ev.provenanceSource} sources={ev.sources} />
        );
      })()}

      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Assessment</T></h1>
          {subtitle && <p className="cl-pagehead__sub">{subtitle}</p>}
        </div>
        <Button variant="gray" icon={Settings2} onClick={toPolicy}>Policy settings</Button>
      </div>

      <Card title="Weekly income forecast" subtitle="Compared against a simple baseline so you can see the model earns its place."
        actions={<Switch label="Show baseline" checked={baseline} onChange={setBaseline} />}>
        {forecastBody()}
      </Card>

      <div className="cl-grid cl-grid--2-1">
        <Card title="Affordability" subtitle="Weekly budget, from cautious income to the largest safe instalment">
          {affordBody()}
        </Card>
        <GroupedList sections={[
          { id: 'a', header: 'Assumptions', rows, footer: 'P25 and P50 are estimates, not guarantees. The officer makes the decision.' },
          ...(policyVersion ? [{ id: 'p', rows: [{
            id: 'policy', title: `Lender policy ${policyVersion}`,
            subtitle: p?.createdAt ? `${t('Applies to assessments from', 'এই তারিখ থেকে মূল্যায়নে প্রযোজ্য')} ${formatDate(p.createdAt, { lang })}` : undefined,
            accessory: 'chevron' as const, onClick: toPolicy,
          }] }] : []),
        ]} />
      </div>
    </>
  );
}
