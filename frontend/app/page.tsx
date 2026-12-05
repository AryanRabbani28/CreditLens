'use client';
import { useRouter } from 'next/navigation';
import { ArrowRight } from 'lucide-react';
import { useLang } from '@/components/creditlens/util';
import { Button, SyntheticBadge } from '@/components/creditlens/core';
import { AppIcon } from '@/components/creditlens/chrome';
import { StatTile } from '@/components/creditlens/data';
import { Card } from '@/components/creditlens/screens/shared';

const STATS = [
  { label: 'MFI borrowers', figure: '33.68M', caption: 'June 2025' },
  { label: 'Licensed MFIs', figure: '693', caption: 'June 2025' },
  { label: 'Early-stage arrears', figure: '8.85%', caption: 'FY2024–25' },
];

export default function Landing() {
  const router = useRouter();
  const lang = useLang();
  return (
    <main className="app-page">
      <header className="app-top">
        <AppIcon size={32} />
        <span className="cl-wordmark">CreditLens</span>
      </header>

      <div className="app-dateline">
        <SyntheticBadge variant="mockup" />
        <Button variant="filled" size="lg" iconAfter={ArrowRight} onClick={() => router.push('/officer')}>Start the demo</Button>
      </div>
      {lang === 'bn' ? (
        <h1 className="app-greeting" lang="bn">
          নগদ প্রবাহ বুঝে ঋণের আকার ঠিক করুন। <span className="is-muted">CreditLens</span> স্টেটমেন্ট ও খাতার ছবি{' '}
          <span className="is-muted">থেকে প্রমাণ তৈরি করে,</span> পরিশোধের সক্ষমতা <span className="is-muted">অনুমান করে, আর</span> সিদ্ধান্ত <span className="is-muted">রেখে দেয়</span> ঋণ কর্মকর্তার হাতে<span className="is-muted">।</span>
        </h1>
      ) : (
        <h1 className="app-greeting">
          Size the loan to the cash flow. <span className="is-muted">CreditLens turns</span> statements and ledger photos{' '}
          <span className="is-muted">into evidence, estimates</span> repayment capacity<span className="is-muted">, and leaves</span> the decision to the officer.
        </h1>
      )}
      <p className="app-lead body">
        CreditLens converts fragmented financial records into traceable evidence, estimates repayment capacity and proposes a repayment schedule.
        The lender pays; the borrower uses it free. It is not a credit score.
      </p>
      <div className="cl-grid cl-grid--4">
        {STATS.map((s) => <StatTile key={s.label} label={`${s.label}, ${s.caption}`} figure={<span className="figure-xl">{s.figure}</span>} />)}
      </div>
      <p className="app-note">As cited in the CreditLens product brief (rev. 2): MRA June 2025 statistics, Bangladesh Bank, BIDS/BRAC studies.</p>

      <div className="cl-grid cl-grid--1-1">
        <Card title="Who pays">
          <p className="app-note">Small and mid-sized MFIs and NGO lenders, who pay per active borrower and per assessment.</p>
        </Card>
        <Card title="Who benefits">
          <p className="app-note">Informal earners, especially women: about 91% of MFI loan accounts are held by women. Borrowers get a free Financial Passport they control.</p>
        </Card>
      </div>

      <Card title="Sustainable Development Goals">
        <ul className="app-list">
          <li><b>SDG 8.10</b> (primary): strengthen the capacity of financial institutions to expand access to financial services.</li>
          <li><b>SDG 5.a</b> (secondary): equal rights to economic resources and financial services for women.</li>
        </ul>
      </Card>
    </main>
  );
}
