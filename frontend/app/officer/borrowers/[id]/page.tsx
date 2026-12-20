'use client';
import { useParams, useRouter } from 'next/navigation';
import { Upload, FileUp, Activity, GitMerge, ChartLine, CalendarRange, Gavel, Bell } from 'lucide-react';
import { formatDate, Masked, useLang } from '@/components/creditlens/util';
import { Button, StatusChip } from '@/components/creditlens/core';
import { GroupedList, SummaryTiles } from '@/components/creditlens/data';
import { Banner, EmptyState } from '@/components/creditlens/feedback';
import { useBorrower, useEvidenceMap } from '@/lib/data/hooks';

const TABS = [
  { id: 'intake', title: 'Intake', sub: 'Consent, statements, ledger photos, declarations', icon: Upload, bn: { title: 'ইনটেক', sub: 'সম্মতি, স্টেটমেন্ট, খাতার ছবি, ঘোষণা' } },
  { id: 'evidence', title: 'Evidence Map', sub: 'Every figure opens its source', icon: Activity, bn: { title: 'প্রমাণ মানচিত্র', sub: 'প্রতিটি সংখ্যা তার উৎস খোলে' } },
  { id: 'reconcile', title: 'Reconcile', sub: 'Check statement rows against ledger lines', icon: GitMerge, bn: { title: 'মিলিয়ে দেখা', sub: 'স্টেটমেন্টের সারির সাথে খাতার লাইন মিলিয়ে দেখুন' } },
  { id: 'assessment', title: 'Assessment', sub: 'Forecast and affordability', icon: ChartLine, bn: { title: 'মূল্যায়ন', sub: 'পূর্বাভাস ও সামর্থ্যের হিসাব' } },
  { id: 'schedule', title: 'Schedule', sub: 'Rigid and fitted repayment schedules', icon: CalendarRange, bn: { title: 'কিস্তির সূচি', sub: 'নির্দিষ্ট ও সামঞ্জস্য করা পরিশোধ সূচি' } },
  { id: 'decision', title: 'Decision', sub: 'Approve, modify or decline', icon: Gavel, bn: { title: 'সিদ্ধান্ত', sub: 'অনুমোদন, পরিবর্তন বা প্রত্যাখ্যান' } },
  { id: 'alerts', title: 'Alerts', sub: 'Early warnings and new weeks', icon: Bell, bn: { title: 'সতর্কতা', sub: 'আগাম সতর্কবার্তা ও নতুন সপ্তাহ' } },
];

export default function Overview() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const lang = useLang();
  const { data: b, error, isPending, refetch } = useBorrower(id);
  const map = useEvidenceMap(id);
  if (isPending) return <span className="cl-skeleton" role="status" aria-busy="true" />;
  if (error || !b) {
    return (
      <Banner tone="critical" title={lang === 'bn' ? 'ঋণগ্রহীতার তথ্য লোড করা যায়নি' : "Couldn't load this borrower"}
        action={<Button onClick={() => refetch()}>{lang === 'bn' ? 'আবার চেষ্টা করুন' : 'Try again'}</Button>}>
        {lang === 'bn' ? 'একটু পরে আবার চেষ্টা করুন।' : 'Try again in a moment.'}
      </Banner>
    );
  }
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><Masked value={b.name} /></h1>
          <p className="cl-pagehead__sub">{b.occupation} · {b.area} · {lang === 'bn' ? 'হালনাগাদ' : 'updated'} {formatDate(b.lastUpdated, { lang })}</p>
        </div>
        <StatusChip status={b.status} />
      </div>
      {map.isPending ? <span className="cl-skeleton" role="status" aria-busy="true" />
        : map.error ? (
          <Banner tone="critical" title={lang === 'bn' ? 'প্রমাণের সারাংশ লোড করা যায়নি' : "Couldn't load the evidence summary"}
            action={<Button onClick={() => map.refetch()}>{lang === 'bn' ? 'আবার চেষ্টা করুন' : 'Try again'}</Button>}>
            {map.error.message}
          </Banner>
        ) : map.data.dateFrom === null ? (
          <EmptyState icon={FileUp} title={lang === 'bn' ? 'এখনও কোনো স্টেটমেন্ট আপলোড করা হয়নি' : 'No statement uploaded yet'}
            action={<Button variant="filled" onClick={() => router.push(`/officer/borrowers/${id}/intake`)}>{lang === 'bn' ? 'ইনটেকে যান' : 'Go to intake'}</Button>}>
            {lang === 'bn' ? 'আয়ের সারাংশ দেখতে একটি বিকাশ স্টেটমেন্ট আপলোড করুন।' : 'Upload a bKash statement to see the income summary.'}
          </EmptyState>
        ) : <SummaryTiles map={map.data} onOpen={() => router.push(`/officer/borrowers/${id}/evidence`)} />}
      <GroupedList sections={[{ id: 'tabs', header: lang === 'bn' ? 'যান' : 'Go to', rows: TABS.map((t) => { const I = t.icon; const l = lang === 'bn' ? t.bn : t; return { id: t.id, title: l.title, subtitle: l.sub, leading: <I size={18} strokeWidth={1.75} />, accessory: 'chevron' as const, onClick: () => router.push(`/officer/borrowers/${id}/${t.id}`) }; }) }]} />
    </>
  );
}
