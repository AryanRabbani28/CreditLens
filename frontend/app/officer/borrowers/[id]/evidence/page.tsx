'use client';
import * as React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { FileUp } from 'lucide-react';
import { formatDate, Masked, T, useLang, type Lang } from '@/components/creditlens/util';
import { Button, SegmentedControl, StatusChip, TextField } from '@/components/creditlens/core';
import { CATEGORY_LABEL, categoryLabel, CoverageBar, StatTile, SummaryTiles, TracedFigure, TransactionTable } from '@/components/creditlens/data';
import { CashFlowChart, type CashFlowPoint } from '@/components/creditlens/charts';
import { EvidenceDrawer, EvidenceStatement, refsToSources, type EvidenceSource } from '@/components/creditlens/evidence';
import { Banner, EmptyState } from '@/components/creditlens/feedback';
import { Card } from '@/components/creditlens/screens/shared';
import { SelectField } from '@/components/app/SelectField';
import { useDemo } from '@/components/app/Providers';
import { useBorrower, useDeclarations, useEvidenceMap, useRecategorise, useTransactions } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { EvidenceMap, TracedValue, Transaction } from '@/lib/data/types';

const withdrawn = (e: unknown) => e instanceof ApiError && e.code === 'CONSENT_WITHDRAWN';
const errorText = (e: unknown) => (e instanceof Error ? e.message : '');
const monthName = (iso: string, lang: Lang) => {
  const [y, m] = iso.split('-').map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString(lang === 'bn' ? 'bn-BD' : 'en-GB', { month: 'short' });
};

/** Appends a correction to one transaction; the original category is kept and shown in the drawer. */
function RecategoriseForm({ tx, borrowerId }: { tx: Transaction; borrowerId: string }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const [category, setCategory] = React.useState(tx.category);
  const [note, setNote] = React.useState('');
  const save = useRecategorise(borrowerId);
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    save.mutate({ txId: tx.id, category, note: note.trim() || undefined }, { onSuccess: () => setNote('') });
  };
  return (
    <form className="app-form" onSubmit={submit}>
      <h3 className="cl-section-label">{t('Correct the category', 'ধরন সংশোধন করুন')}</h3>
      <SelectField label={t('Category', 'ধরন')} value={category} disabled={save.isPending} onChange={(e) => setCategory(e.target.value)}>
        {Object.entries(CATEGORY_LABEL).map(([k, v]) => <option key={k} value={k}>{v[lang]}</option>)}
      </SelectField>
      <TextField label={t('Note (optional)', 'নোট (ঐচ্ছিক)')} maxLength={500} value={note} disabled={save.isPending} onChange={(e) => setNote(e.target.value)} />
      <div>
        <Button type="submit" variant="filled" disabled={save.isPending || category === tx.category}>
          {save.isPending ? t('Saving…', 'সংরক্ষণ হচ্ছে…') : t('Save correction', 'সংশোধন সংরক্ষণ করুন')}
        </Button>
      </div>
      {save.error && (
        <Banner tone="critical" title={withdrawn(save.error) ? t('Statement consent was withdrawn', 'স্টেটমেন্টের সম্মতি প্রত্যাহার করা হয়েছে') : t("Couldn't save the correction", 'সংশোধন সংরক্ষণ করা যায়নি')}>
          {errorText(save.error)}
        </Banner>
      )}
    </form>
  );
}

interface Open { key: string; label: string; tv: TracedValue; txId?: string }

function Loaded({ id, map, txs }: { id: string; map: EvidenceMap; txs: Transaction[] }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const decl = useDeclarations(id);
  const [period, setPeriod] = React.useState<'weekly' | 'monthly'>('weekly');
  const [open, setOpen] = React.useState<Open | null>(null);
  const tx = open?.txId ? txs.find((x) => x.id === open.txId) : undefined;

  const rows = period === 'weekly' ? map.weekly : map.monthly;
  const points: CashFlowPoint[] = period === 'weekly'
    ? map.weekly.map((w) => ({ weekStart: w.weekStart, inflow: w.inflow.value, outflow: w.outflow.value, lean: w.lean }))
    : map.monthly.map((x) => ({ weekStart: x.monthStart, label: monthName(x.monthStart, lang), inflow: x.inflow.value, outflow: x.outflow.value, lean: false }));
  const selected = open ? points.findIndex((p) => `${period}:${p.weekStart}` === open.key) : -1;
  const selectPoint = (p: CashFlowPoint, i: number) => {
    const when = period === 'weekly' ? t(`week of ${formatDate(p.weekStart, { lang, short: true })}`, `${formatDate(p.weekStart, { lang, short: true })} সপ্তাহ`) : p.label;
    setOpen({ key: `${period}:${p.weekStart}`, label: `${t('Inflow', 'আয়')} · ${when}`, tv: rows[i].inflow });
  };
  const openTv = (key: string, label: string, tv: TracedValue) => setOpen({ key, label, tv });
  const openTx = (r: Transaction) => setOpen({
    key: `tx:${r.id}`, txId: r.id, label: `${t('Transaction', 'লেনদেন')} · ${formatDate(r.date, { lang, short: true })}`,
    tv: { value: r.direction === 'in' ? r.amount : -r.amount, unit: 'BDT', provenance: r.provenance, refs: [r.source] },
  });

  let sources: EvidenceSource[] = [];
  if (open) {
    // for one transaction the row is named by its description (the drawer masks titles in privacy mode)
    sources = refsToSources(open.tv.refs, open.key, decl.data ?? []).map((s) => (tx && s.kind === 'statement_row' ? { ...s, title: tx.description } : s));
    (tx?.corrections ?? []).forEach((c, i) => sources.push({
      id: `${open.key}-c${i}`, kind: 'correction',
      title: `${categoryLabel(c.from, lang)} → ${categoryLabel(c.to, lang)}${c.note ? ` · ${c.note}` : ''}`,
      meta: `${c.by} · ${formatDate(c.at, { lang })}`,
    }));
  }
  const hasRows = !!open?.tv.refs.some((r) => r.kind === 'statement_row');
  const range = map.dateFrom && map.dateTo ? `${formatDate(map.dateFrom, { lang, short: true })} – ${formatDate(map.dateTo, { lang })}` : '—';
  const weeksLabel = t('Weeks of records', 'তথ্যের সপ্তাহ');

  return (
    <>
      {open && (
        <EvidenceDrawer onClose={() => setOpen(null)} label={open.label} value={open.tv.value} unit={open.tv.unit} provenance={open.tv.provenance}
          provenanceSource={hasRows ? t('bKash statement', 'বিকাশ স্টেটমেন্ট') : undefined} sources={sources}>
          {(tx || hasRows) && (
            <>
              {tx && <RecategoriseForm key={tx.id} tx={tx} borrowerId={id} />}
              {hasRows && <EvidenceStatement key={open.key} refs={open.tv.refs} height={460} />}
            </>
          )}
        </EvidenceDrawer>
      )}

      {map.coverage && map.dateFrom && map.dateTo && (
        <Card title="Coverage" subtitle={t('How much of weekly income the records actually show', 'সাপ্তাহিক আয়ের কতটা রেকর্ডে দেখা যায়')}>
          <CoverageBar {...map.coverage} from={map.dateFrom} to={map.dateTo} weeks={map.weeksOfRecords} />
        </Card>
      )}

      {/* ponytail: the reconciled-income tile and the "Week of 30 Nov" reconciliation card return with the reconciliation and ledger slices. */}
      <SummaryTiles map={map} onOpen={openTv} activeKey={open?.key}>
        <StatTile label={weeksLabel}
          figure={<TracedFigure value={map.weeksOfRecords} unit="weeks" provenance="observed" label={weeksLabel} size="xl" active={open?.key === 'weeks'}
            onOpen={() => openTv('weeks', weeksLabel, { value: map.weeksOfRecords, unit: 'weeks', provenance: 'observed', refs: txs.map((x) => x.source) })} />}
          caption={range} />
      </SummaryTiles>

      <Card title="Weekly cash flow" subtitle={t('Inflows above the line, outflows below. Shaded weeks are lean.', 'আয় রেখার উপরে, খরচ নিচে। ছায়াযুক্ত সপ্তাহগুলো কম আয়ের।')}
        actions={<SegmentedControl size="sm" label={t('Period', 'সময়কাল')} value={period} onChange={setPeriod}
          options={[{ value: 'weekly', label: t('Weekly', 'সাপ্তাহিক') }, { value: 'monthly', label: t('Monthly', 'মাসিক') }]} />}>
        {points.length > 0
          ? <CashFlowChart data={points} obligations={period === 'weekly' ? map.summary.obligations?.value : undefined} height={280}
              onSelect={selectPoint} selectedIndex={selected >= 0 ? selected : undefined} />
          : <p className="cl-note">{period === 'weekly' ? t('No complete week of records yet.', 'এখনও কোনো পূর্ণ সপ্তাহের তথ্য নেই।') : t('No complete calendar month of records yet.', 'এখনও কোনো পূর্ণ মাসের তথ্য নেই।')}</p>}
      </Card>

      <Card pad={false} title="Transactions" subtitle={t('Category, confidence and the reason behind it. Officers can correct any row.', 'ধরন, নির্ভরযোগ্যতা ও তার কারণ। কর্মকর্তা যেকোনো সারি সংশোধন করতে পারেন।')}>
        <TransactionTable rows={txs} activeId={open?.txId} onOpen={openTx} />
      </Card>
    </>
  );
}

export default function Page() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const { newWeekUploaded } = useDemo();
  const borrower = useBorrower(id);
  const map = useEvidenceMap(id);
  const txs = useTransactions(id);
  const b = borrower.data;
  const m = map.data;
  const error = map.error ?? txs.error;

  const body = () => {
    if (map.isPending || txs.isPending) return <div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">{t('Loading evidence…', 'প্রমাণ লোড হচ্ছে…')}</span><span className="cl-skeleton" /><span className="cl-skeleton" /><span className="cl-skeleton" /></div>;
    if (error) {
      return withdrawn(error)
        ? <Banner tone="info" title={t('Statement consent was withdrawn', 'স্টেটমেন্টের সম্মতি প্রত্যাহার করা হয়েছে')}>{t('Record consent again in Intake to see this evidence.', 'এই প্রমাণ দেখতে ইনটেকে আবার সম্মতি নথিভুক্ত করুন।')}</Banner>
        : <Banner tone="critical" title={t("Couldn't load the evidence map", 'প্রমাণের মানচিত্র লোড করা যায়নি')}
            action={<Button onClick={() => { map.refetch(); txs.refetch(); }}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>{errorText(error)}</Banner>;
    }
    if (m!.weeksOfRecords === 0 && txs.data!.length === 0) {
      return (
        <EmptyState icon={FileUp} title={t('No statement uploaded yet', 'এখনও কোনো স্টেটমেন্ট আপলোড করা হয়নি')}
          action={<Button variant="filled" onClick={() => router.push(`/officer/borrowers/${id}/intake`)}>{t('Go to intake', 'ইনটেকে যান')}</Button>}>
          {t('Upload a bKash statement to see weekly income, lean weeks and every transaction with its source.', 'সাপ্তাহিক আয়, কম আয়ের সপ্তাহ এবং উৎসসহ প্রতিটি লেনদেন দেখতে একটি বিকাশ স্টেটমেন্ট আপলোড করুন।')}
        </EmptyState>
      );
    }
    return <Loaded id={id} map={m!} txs={txs.data!} />;
  };

  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Evidence Map</T></h1>
          <p className="cl-pagehead__sub">
            {b && <><Masked value={b.name} /> · {t('Updated', 'হালনাগাদ')} {formatDate(b.lastUpdated, { lang })}</>}
            {m && m.weeksOfRecords > 0 && m.dateFrom && m.dateTo && ` · ${formatDate(m.dateFrom, { lang, short: true })} – ${formatDate(m.dateTo, { lang })} · ${m.weeksOfRecords} ${t('weeks of records', 'সপ্তাহের তথ্য')}`}
          </p>
        </div>
        {b && <StatusChip status={id === 'rina' && newWeekUploaded ? 'alert' : b.status} />}
      </div>
      {body()}
    </>
  );
}
