'use client';
import * as React from 'react';
import { Lock, ShieldCheck } from 'lucide-react';
import { formatBDT, LangProvider } from '@/components/creditlens/util';
import { AppIcon } from '@/components/creditlens/chrome';
import { ProvenanceTag, SegmentedControl, SyntheticBadge } from '@/components/creditlens/core';
import { useDemo } from './Providers';

type PubState = 'valid' | 'revoked' | 'expired' | 'invalid';

export function PublicPassport() {
  const { passportRevoked } = useDemo();
  const [pick, setPick] = React.useState<PubState | null>(null);
  const pub = pick ?? (passportRevoked ? 'revoked' : 'valid');
  return (
    <LangProvider lang="bn">
      <main className="app-col">
        <header className="app-top">
          <AppIcon size={28} />
          <span className="cl-wordmark">CreditLens</span>
          <SyntheticBadge variant="mockup" />
        </header>
        {pub === 'valid' ? (
          <>
            <div className="cl-pubhead">
              <ShieldCheck size={18} strokeWidth={2} />
              <div><b className="cl-bn">ঋণগ্রহীতা শেয়ার করেছেন</b><span>Shared by the borrower · expires 11 Dec 2026, 3:00 PM</span></div>
            </div>
            <div className="cl-pubfig">
              {[
                { bn: 'গড় সাপ্তাহিক আয়', en: 'Average weekly income', v: formatBDT(13306, { lang: 'bn' }), p: 'observed' as const, s: 'বিকাশ স্টেটমেন্ট' },
                { bn: 'কম আয়ের সপ্তাহ', en: 'Lean weeks, last 16', v: '৪টি', p: 'observed' as const, s: 'স্টেটমেন্ট' },
                { bn: 'চলমান ঋণ', en: 'Existing obligations', v: `${formatBDT(1500, { lang: 'bn' })}/সপ্তাহ`, p: 'declared' as const, s: 'ঋণগ্রহীতা' },
                { bn: 'কিস্তি পরিশোধ', en: 'Instalments paid on time', v: '১৬/১৬', p: 'observed' as const, s: 'স্টেটমেন্ট' },
              ].map((f) => (
                <div key={f.en} className="cl-pubfig__row">
                  <div><div className="cl-bn cl-strong">{f.bn}</div><div className="cl-muted cl-foot">{f.en}</div></div>
                  <div className="cl-pubfig__v"><span className="cl-bn">{f.v}</span><ProvenanceTag kind={f.p} source={f.s} lang="bn" /></div>
                </div>
              ))}
            </div>
            <p className="cl-pubfoot">CreditLens Financial Passport · evidence summary, not a credit score.</p>
          </>
        ) : (
          <div className="cl-pubstate">
            <span className="cl-pubstate__icon"><Lock size={26} strokeWidth={1.9} /></span>
            <h2 className="cl-bn">{pub === 'revoked' ? 'ঋণগ্রহীতা অনুমতি প্রত্যাহার করেছেন' : pub === 'expired' ? 'লিংকের মেয়াদ শেষ' : 'লিংকটি সঠিক নয়'}</h2>
            <p>{pub === 'revoked' ? 'The borrower has withdrawn access.' : pub === 'expired' ? 'This link has expired. Ask the borrower for a new one.' : 'This link is not valid.'}</p>
          </div>
        )}
        <div style={{ display: 'grid', justifyItems: 'center', gap: 6 }}>
          <span className="cl-foot cl-muted">Preview state (mockup control)</span>
          <SegmentedControl size="sm" label="Preview state" value={pub} onChange={setPick}
            options={[{ value: 'valid', label: 'Valid' }, { value: 'revoked', label: 'Revoked' }, { value: 'expired', label: 'Expired' }, { value: 'invalid', label: 'Invalid' }]} />
        </div>
      </main>
    </LangProvider>
  );
}
