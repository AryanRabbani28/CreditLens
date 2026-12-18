'use client';
import * as React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { NotebookPen } from 'lucide-react';
import { Button, ProvenanceTag } from '@/components/creditlens/core';
import { TracedFigure } from '@/components/creditlens/data';
import { EvidenceDrawer, EvidenceLedger, EvidenceStatement, ReconcileMatch, refsToSources } from '@/components/creditlens/evidence';
import { Banner, EmptyState } from '@/components/creditlens/feedback';
import { formatDate, T, useLang } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { useDecideMatch, useReconciliation } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { Reconciliation, TracedValue } from '@/lib/data/types';

type Summary = NonNullable<Reconciliation['summary']>;
interface Open { key: string; label: string; tv: TracedValue }

const code = (e: unknown) => (e instanceof ApiError ? e.code : '');

export default function Page() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const q = useReconciliation(id);
  const decide = useDecideMatch(id);
  const [skipped, setSkipped] = React.useState<Set<string>>(new Set());
  const [open, setOpen] = React.useState<Open | null>(null);

  const body = () => {
    if (q.isPending) return <div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">{t('Loading reconciliation…', 'হিসাব মিলানো লোড হচ্ছে…')}</span><span className="cl-skeleton" /><span className="cl-skeleton" /></div>;
    if (q.error) {
      return code(q.error) === 'CONSENT_WITHDRAWN'
        ? <Banner tone="info" title={t('Consent was withdrawn', 'সম্মতি প্রত্যাহার করা হয়েছে')}>{q.error.message}</Banner>
        : <Banner tone="critical" title={t("Couldn't load reconciliation", 'হিসাব মিলানো লোড করা যায়নি')} action={<Button onClick={() => q.refetch()}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>{q.error.message}</Banner>;
    }
    const { candidates, summary } = q.data;
    if (!summary) {
      return (
        <EmptyState icon={NotebookPen} title={t('No ledger pages to reconcile', 'মিলানোর মতো খাতার পাতা নেই')}
          action={<Button variant="filled" onClick={() => router.push(`/officer/borrowers/${id}/evidence`)}>{t('Open the Evidence Map', 'প্রমাণের মানচিত্র খুলুন')}</Button>}>
          {t('Reconciliation compares paper-ledger lines with bKash rows. This borrower has no ledger pages yet.', 'হিসাব মিলানো কাগজের খাতার লাইন বিকাশের সারির সাথে তুলনা করে। এই ঋণগ্রহীতার এখনো খাতার পাতা নেই।')}
        </EmptyState>
      );
    }
    const act = (matchId: string, a: 'confirm' | 'reject' | 'skip' | 'undo') => {
      setSkipped((s) => { const n = new Set(s); if (a === 'skip') n.add(matchId); else n.delete(matchId); return n; });
      if (a !== 'skip' && !(a === 'undo' && candidates.find((c) => c.id === matchId)?.status === 'pending')) decide.mutate({ matchId, action: a });
    };
    return (
      <>
        {decide.error && (
          <Banner tone="critical" title={t("Couldn't save the decision", 'সিদ্ধান্ত সংরক্ষণ করা যায়নি')}>
            {code(decide.error) === 'ALREADY_MATCHED'
              ? t('One side of this match is already confirmed as a duplicate in another match. Undo that one first.', 'এই মিলের একটি দিক অন্য মিলে আগেই ডুপ্লিকেট হিসেবে নিশ্চিত। আগে সেটি ফিরিয়ে নিন।')
              : decide.error.message}
          </Banner>
        )}
        {candidates.length === 0
          ? <p className="app-note">{t('No ledger line matches a bKash row (same amount and direction, at most 2 days apart).', 'কোনো খাতার লাইন বিকাশের সারির সাথে মেলেনি (একই পরিমাণ ও দিক, সর্বোচ্চ ২ দিনের ব্যবধান)।')}</p>
          : candidates.map((c) => (
            <ReconcileMatch key={c.id} match={c} skipped={skipped.has(c.id)} busy={decide.isPending}
              onDecide={(a) => act(c.id, a)} onUndo={() => act(c.id, 'undo')}
              onOpenRow={() => setOpen({ key: `row:${c.id}`, label: `${t('Statement row', 'স্টেটমেন্টের সারি')} ${c.digital.source.rowIndex + 1}`, tv: { value: c.digital.amount, unit: 'BDT', provenance: 'observed', refs: [c.digital.source] } })}
              onOpenPhoto={() => setOpen({ key: `entry:${c.id}`, label: `${t('Ledger entry', 'খাতার এন্ট্রি')} ${c.ledger.n}`, tv: { value: c.ledger.amount, unit: 'BDT', provenance: 'declared', refs: [c.ledger.source] } })} />
          ))}
        <SummaryCard s={summary} onOpen={(key, label, tv) => setOpen({ key, label, tv })} />
      </>
    );
  };

  const hasRows = !!open?.tv.refs.some((r) => r.kind === 'statement_row');
  const hasLedger = !!open?.tv.refs.some((r) => r.kind === 'ledger_entry');
  const pending = q.data?.candidates.filter((c) => c.status === 'pending').length ?? 0;
  return (
    <>
      {open && (
        <EvidenceDrawer onClose={() => setOpen(null)} label={open.label} value={open.tv.value} unit={open.tv.unit} provenance={open.tv.provenance}
          provenanceSource={open.tv.provenance === 'observed' ? t('bKash statement', 'বিকাশ স্টেটমেন্ট') : open.tv.provenance === 'declared' ? t('paper ledger', 'কাগজের খাতা') : undefined}
          sources={refsToSources(open.tv.refs, open.key, [])}>
          {hasRows && <EvidenceStatement key={`s-${open.key}`} refs={open.tv.refs} height={460} />}
          {hasLedger && <EvidenceLedger key={`l-${open.key}`} borrowerId={id} refs={open.tv.refs} height={460} />}
        </EvidenceDrawer>
      )}
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Reconciliation</T></h1>
          {q.data?.summary && (
            <p className="cl-pagehead__sub">
              {t(`${q.data.candidates.length} possible duplicate${q.data.candidates.length === 1 ? '' : 's'} between the statement and the ledger · ${pending} waiting for review · nothing is merged automatically`,
                `স্টেটমেন্ট ও খাতার মধ্যে ${q.data.candidates.length}টি সম্ভাব্য ডুপ্লিকেট · ${pending}টি পর্যালোচনার অপেক্ষায় · কিছুই নিজে থেকে মেলানো হয় না`)}
            </p>
          )}
        </div>
      </div>
      {body()}
    </>
  );
}

function SummaryCard({ s, onOpen }: { s: Summary; onOpen: (key: string, label: string, tv: TracedValue) => void }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const lines: { key: string; label: string; tv: TracedValue; signed?: boolean; total?: boolean }[] = [
    { key: 'digital', label: t('bKash business income', 'বিকাশে ব্যবসার আয়'), tv: s.digitalIncome },
    { key: 'ledger', label: t('Ledger income (photographed pages)', 'খাতার আয় (ছবি তোলা পাতা)'), tv: s.ledgerIncome },
    { key: 'dup', label: t('Confirmed duplicates, counted once', 'নিশ্চিত ডুপ্লিকেট, একবার গোনা'), tv: { ...s.confirmedDuplicates, value: -s.confirmedDuplicates.value }, signed: true },
    { key: 'total', label: t('Reconciled income estimate', 'মিলানোর পর আয়ের অনুমান'), tv: s.reconciledIncome, total: true },
  ];
  return (
    <Card title={`${formatDate(s.dateFrom, { lang, short: true })} – ${formatDate(s.dateTo, { lang })}`}
      subtitle={t('Income over the ledger’s dates. Only confirmed duplicates are subtracted.', 'খাতার তারিখগুলোর আয়। শুধু নিশ্চিত ডুপ্লিকেট বাদ দেওয়া হয়।')}>
      <dl className="cl-recon">
        {lines.map((r) => (
          <div key={r.key} className={r.total ? 'is-total' : undefined}>
            <dt>{r.label} <ProvenanceTag kind={r.tv.provenance} compact lang={lang} /></dt>
            <dd>
              {r.tv.refs.length > 0
                ? <TracedFigure value={r.tv.value} provenance={r.tv.provenance} label={r.label} signed={r.signed} size={r.total ? 'lg' : 'md'} onOpen={() => onOpen(r.key, r.label, r.tv)} />
                : <span>{t('None confirmed yet', 'এখনো কিছু নিশ্চিত হয়নি')}</span>}
            </dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}
