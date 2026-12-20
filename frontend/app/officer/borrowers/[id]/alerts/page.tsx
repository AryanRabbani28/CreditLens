'use client';
import * as React from 'react';
import { useParams } from 'next/navigation';
import { Upload } from 'lucide-react';
import { formatDate, T, useLang } from '@/components/creditlens/util';
import { Button } from '@/components/creditlens/core';
import { AlertCard, Banner, ChangeSummary } from '@/components/creditlens/feedback';
import { EvidenceDrawer, EvidenceStatement, refsToSources } from '@/components/creditlens/evidence';
import { Card } from '@/components/creditlens/screens/shared';
import { useDemo } from '@/components/app/Providers';
import { useAlerts, useBorrower, useDecisions, useReplayWeek } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { Alert, ChangeLine, SourceRef } from '@/lib/data/types';

interface Drawer { id: string; label: { en: string; bn: string }; refs: SourceRef[]; value: number; unit: 'BDT' | 'count' | 'weeks'; provenance: 'observed' | 'forecast' }

const TITLES: Record<Alert['type'], { en: string; bn: string }> = {
  pressure_week: { en: 'Repayment-pressure weeks ahead', bn: 'সামনে কিস্তি দেওয়ার চাপের সপ্তাহ' },
  stale_records: { en: 'Stale records', bn: 'পুরোনো রেকর্ড' },
};

export default function Page() {
  const { id } = useParams<{ id: string }>();
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const { newWeekUploaded, setNewWeekUploaded } = useDemo();
  const borrower = useBorrower(id);
  const q = useAlerts(id);
  const replay = useReplayWeek();
  const decisions = useDecisions();
  const hasDecision = !!decisions.data?.some((d) => d.borrowerId === id);
  const [open, setOpen] = React.useState<Drawer | null>(null);
  const openAlert = (a: Alert) => setOpen({ id: a.id, label: TITLES[a.type], refs: a.refs,
    value: a.weeks?.length ?? a.refs.length, unit: a.weeks ? 'weeks' : 'count', provenance: a.type === 'pressure_week' ? 'forecast' : 'observed' });
  const openLine = (l: ChangeLine) => setOpen({ id: `change-${l.key}`, label: l.area, refs: l.refs,
    ...(l.value === null ? { value: l.refs.length, unit: 'count' as const } : { value: l.value, unit: l.unit }),
    provenance: l.key === 'records' ? 'observed' : 'forecast' });
  // the server saying it is already on the statement counts as added; /demo reset clears newWeekUploaded
  const addWeek = () => replay.mutate(undefined, {
    onSuccess: () => setNewWeekUploaded(true),
    onError: (e) => { if (e instanceof ApiError && e.code === 'WEEK_ALREADY_ADDED') setNewWeekUploaded(true); },
  });

  const replayError = () => {
    const e = replay.error;
    if (!e) return null;
    if (e instanceof ApiError && e.code === 'WEEK_ALREADY_ADDED') return null; // shown as the added state next to the button
    if (e instanceof ApiError && e.status === 404) {
      return <Banner tone="info" title={t('Demo controls are off on this server', 'এই সার্ভারে ডেমো নিয়ন্ত্রণ বন্ধ')}>{t('Set DEMO_CONTROLS=1 on the API to add the prepared week.', 'প্রস্তুত সপ্তাহ যোগ করতে API-তে DEMO_CONTROLS=1 দিন।')}</Banner>;
    }
    return <Banner tone="critical" title={t("Couldn't add the new week", 'নতুন সপ্তাহ যোগ করা যায়নি')} action={<Button onClick={addWeek}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>{e.message}</Banner>;
  };

  const body = () => {
    if (q.isPending) return <div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">{t('Loading alerts…', 'সতর্কতা লোড হচ্ছে…')}</span><span className="cl-skeleton" /><span className="cl-skeleton" /></div>;
    if (q.error) {
      return q.error instanceof ApiError && q.error.code === 'CONSENT_WITHDRAWN'
        ? <Banner tone="info" title={t('Statement consent was withdrawn', 'স্টেটমেন্টের সম্মতি প্রত্যাহার করা হয়েছে')}>{t('Alerts run on the statement. Record consent again in Intake to run them.', 'সতর্কতা স্টেটমেন্টের উপর চলে। চালাতে ইনটেকে আবার সম্মতি নথিভুক্ত করুন।')}</Banner>
        : <Banner tone="critical" title={t("Couldn't load alerts", 'সতর্কতা লোড করা যায়নি')} action={<Button onClick={() => q.refetch()}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>{q.error.message}</Banner>;
    }
    if (q.data.length === 0) {
      return (
        <Banner tone="neutral" title={t('No open alerts', 'কোনো খোলা সতর্কতা নেই')}>
          {t('Rules check for repayment-pressure weeks against the agreed schedule and for stale records. Pressure weeks need a recorded decision.',
            'নিয়মগুলো সম্মত কিস্তির সূচি অনুযায়ী চাপের সপ্তাহ এবং পুরোনো রেকর্ড খোঁজে। চাপের সপ্তাহ দেখতে আগে একটি সিদ্ধান্ত নথিভুক্ত করতে হবে।')}
        </Banner>
      );
    }
    return q.data.map((a) => (
      <AlertCard key={a.id} title={TITLES[a.type]} message={a.message} rule={a.rule} facts={a.facts} triggeredAt={a.triggeredAt} onViewSource={() => openAlert(a)} />
    ));
  };

  const hasRows = !!open?.refs.some((r) => r.kind === 'statement_row');
  return (
    <>
      {open && (
        <EvidenceDrawer onClose={() => setOpen(null)} label={t(open.label.en, open.label.bn)}
          value={open.value} unit={open.unit} provenance={open.provenance}
          sources={refsToSources(open.refs, open.id, [])}>
          {hasRows && <EvidenceStatement key={open.id} refs={open.refs} height={460} />}
        </EvidenceDrawer>
      )}
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Alerts</T></h1>
          <p className="cl-pagehead__sub">
            {borrower.data && `${t('Records updated', 'রেকর্ড হালনাগাদ')} ${formatDate(borrower.data.lastUpdated, { lang })} · `}
            {t('rules run every time this page loads', 'এই পাতা খুললেই নিয়মগুলো চলে')}
          </p>
        </div>
        {/* The prepared synthetic week is Rina's only (backend/app/demo_data.py). */}
        {id === 'rina' && (
          <Button variant="filled" icon={Upload} onClick={addWeek} disabled={replay.isPending || newWeekUploaded || !hasDecision} aria-busy={replay.isPending}>
            {replay.isPending ? t('Reading the new week…', 'নতুন সপ্তাহ পড়া হচ্ছে…') : newWeekUploaded ? t('New week added', 'নতুন সপ্তাহ যোগ হয়েছে') : t('Add new week', 'নতুন সপ্তাহ যোগ করুন')}
          </Button>
        )}
      </div>
      {id === 'rina' && (newWeekUploaded || !hasDecision) && (
        <p className="app-note">{newWeekUploaded
          ? t('New week added. Reset at /demo to add it again.', 'নতুন সপ্তাহ যোগ হয়েছে। আবার যোগ করতে /demo-তে রিসেট করুন।')
          : t('Record a decision first, so the new week is checked against an agreed schedule.', 'আগে একটি সিদ্ধান্ত নথিভুক্ত করুন, যাতে নতুন সপ্তাহ সম্মত সূচির সঙ্গে মিলিয়ে দেখা যায়।')}</p>
      )}
      {replayError()}
      {replay.data && (
        <Card title={t('New week added', 'নতুন সপ্তাহ যোগ হয়েছে')}
          subtitle={`${t('Synthetic statement', 'সিন্থেটিক স্টেটমেন্ট')} · ${replay.data.document.rowCount} ${t('rows', 'সারি')} · ${formatDate(replay.data.document.dateFrom, { lang })} – ${formatDate(replay.data.document.dateTo, { lang })}`}>
          <ChangeSummary title={t('What changed', 'কী বদলেছে')}
            lines={replay.data.changes.map((l) => ({ area: t(l.area.en, l.area.bn), before: t(l.before.en, l.before.bn), after: t(l.after.en, l.after.bn), tone: l.tone }))}
            onOpenLine={(line) => { const l = replay.data.changes.find((c) => t(c.area.en, c.area.bn) === line.area); if (l) openLine(l); }} />
        </Card>
      )}
      {body()}
    </>
  );
}
