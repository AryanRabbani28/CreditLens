'use client';
import * as React from 'react';
import { Lock, ShieldCheck } from 'lucide-react';
import { formatBDT, formatDate, formatDateTime, formatNumber, LangProvider, Masked } from '@/components/creditlens/util';
import { AppIcon } from '@/components/creditlens/chrome';
import { Button, ProvenanceTag, SyntheticBadge } from '@/components/creditlens/core';
import { usePublicPassport } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { PublicPassport as Passport } from '@/lib/data/types';
import { PASSPORT_FIELDS } from '@/lib/mock';

type Figure = Passport['figures'][number];

const STATES = {
  PASSPORT_REVOKED: { bn: 'ঋণগ্রহীতা অনুমতি প্রত্যাহার করেছেন', en: 'The borrower has withdrawn access.' },
  CONSENT_WITHDRAWN: { bn: 'ঋণগ্রহীতা অনুমতি প্রত্যাহার করেছেন', en: 'The borrower has withdrawn access.' },
  PASSPORT_EXPIRED: { bn: 'লিংকের মেয়াদ শেষ', en: 'This link has expired. Ask the borrower for a new one.' },
  PASSPORT_NOT_FOUND: { bn: 'লিংকটি সঠিক নয়', en: 'This link is not valid.' },
} as const;

const SOURCE: Record<Figure['provenance'], string> = { observed: 'বিকাশ স্টেটমেন্ট', inferred: 'স্টেটমেন্ট থেকে হিসাব', declared: 'ঋণগ্রহীতা' };

/** The value cell: Bangla first, English below. */
function value(f: Figure): { bn: React.ReactNode; en: string } {
  if (f.id === 'identity') return { bn: <><Masked value={f.name ?? ''} kind="name" /> · {f.area}</>, en: 'Name and area, recorded at intake' };
  if (f.value === null || f.value === undefined) return { bn: 'রেকর্ড নেই', en: 'No statement records' };
  const weeks = `${formatNumber(f.of ?? 0, 'bn')} সপ্তাহের`;
  switch (f.id) {
    case 'income': return { bn: `${formatBDT(f.value, { lang: 'bn' })}/সপ্তাহ`, en: `${formatBDT(f.value)} a week, average of the last ${f.of} weeks` };
    case 'lean': return { bn: `${weeks} মধ্যে ${formatNumber(f.value, 'bn')}টি`, en: `${f.value} of ${f.of} weeks had income under 80% of a typical week` };
    case 'obligations': return f.value === 0
      ? { bn: 'কোনো কিস্তি নথিভুক্ত নেই', en: 'No existing instalments recorded' }
      : { bn: `${formatBDT(f.value, { lang: 'bn' })}/সপ্তাহ`, en: `${formatBDT(f.value)} a week to other lenders` };
    default: return { bn: `${weeks} মধ্যে ${formatNumber(f.value, 'bn')}টিতে`, en: `An instalment was paid in ${f.value} of ${f.of} weeks` };
  }
}

function Shell({ synthetic, children }: { synthetic: boolean; children: React.ReactNode }) {
  return (
    <LangProvider lang="bn">
      <main className="app-col">
        <header className="app-top">
          <AppIcon size={28} />
          <span className="cl-wordmark">CreditLens</span>
          {synthetic && <SyntheticBadge variant="synthetic" />}
        </header>
        {children}
      </main>
    </LangProvider>
  );
}

function Closed({ bn, en }: { bn: string; en: string }) {
  return (
    <div className="cl-pubstate">
      <span className="cl-pubstate__icon"><Lock size={26} strokeWidth={1.9} /></span>
      <h2 className="cl-bn">{bn}</h2>
      <p>{en}</p>
    </div>
  );
}

export function PublicPassport() {
  const [token, setToken] = React.useState<string | null | undefined>(undefined); // undefined until read
  React.useEffect(() => {
    // a new link pasted into the same tab only changes the fragment, which doesn't reload the page
    const read = () => setToken(window.location.hash.slice(1) || null);
    read();
    window.addEventListener('hashchange', read);
    return () => window.removeEventListener('hashchange', read);
  }, []);
  const q = usePublicPassport(token ?? null);

  if (token === null) return <Shell synthetic={false}><Closed {...STATES.PASSPORT_NOT_FOUND} /></Shell>;
  if (token === undefined || q.isPending) {
    return <Shell synthetic={false}><div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">পাসপোর্ট লোড হচ্ছে… Loading…</span><span className="cl-skeleton" /><span className="cl-skeleton" /></div></Shell>;
  }
  if (q.error) {
    const known = q.error instanceof ApiError && q.error.code in STATES ? STATES[q.error.code as keyof typeof STATES] : null;
    return (
      <Shell synthetic={false}>
        {known ? <Closed {...known} /> : (
          <div className="cl-pubstate">
            <h2 className="cl-bn">পাসপোর্ট লোড করা যায়নি</h2>
            <p>Couldn&apos;t load the Passport. Check the connection and try again.</p>
            <Button onClick={() => q.refetch()}>আবার চেষ্টা করুন · Try again</Button>
          </div>
        )}
      </Shell>
    );
  }
  const p = q.data;
  return (
    <Shell synthetic={p.synthetic}>
      <div className="cl-pubhead">
        <ShieldCheck size={18} strokeWidth={2} />
        <div>
          <b className="cl-bn">ঋণগ্রহীতা শেয়ার করেছেন · মেয়াদ {formatDateTime(p.expiresAt, 'bn')}</b>
          <span>Shared by the borrower · expires {formatDateTime(p.expiresAt)}{p.asOf && ` · records to ${formatDate(p.asOf)}`}</span>
        </div>
      </div>
      <div className="cl-pubfig">
        {p.figures.map((f) => {
          const label = PASSPORT_FIELDS.find((x) => x.id === f.id)!;
          const v = value(f);
          return (
            <div key={f.id} className="cl-pubfig__row">
              <div><div className="cl-bn cl-strong">{label.bn}</div><div className="cl-muted cl-foot">{label.en}</div></div>
              <div className="cl-pubfig__v">
                <span className="cl-bn">{v.bn}</span>
                <span className="cl-muted cl-foot">{v.en}</span>
                <ProvenanceTag kind={f.provenance} source={SOURCE[f.provenance]} lang="bn" />
              </div>
            </div>
          );
        })}
      </div>
      <p className="cl-pubfoot cl-bn">ঋণগ্রহীতার নিজের রেকর্ডের সারাংশ। এটি কোনো সিদ্ধান্ত নয়; ঋণদাতা সিদ্ধান্ত নেন।</p>
      <p className="cl-pubfoot">A summary of the borrower&apos;s own records, shared by the borrower. It is not a decision; the lender decides.</p>
    </Shell>
  );
}
