'use client';
import * as React from 'react';
import Link from 'next/link';
import { Ban, Link2 } from 'lucide-react';
import { formatDate, LangProvider } from '@/components/creditlens/util';
import { AppIcon } from '@/components/creditlens/chrome';
import { Button, SegmentedControl, SyntheticBadge } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { passport } from '@/components/creditlens/fixtures';
import { ShareCard } from '@/components/creditlens/passport';
import { CancelButton } from '@/components/app/CancelButton';
import { useDemo } from '@/components/app/Providers';
import { PASSPORT_FIELDS } from '@/lib/mock';

export default function Passport() {
  const { passportRevoked, setPassportRevoked } = useDemo();
  const [fields, setFields] = React.useState(() => Object.fromEntries(PASSPORT_FIELDS.map((f) => [f.id, f.on])));
  const [expiry, setExpiry] = React.useState<'24h' | '7d' | '30d'>('7d');
  const [created, setCreated] = React.useState(false);
  const [revoking, setRevoking] = React.useState(false);
  const [url, setUrl] = React.useState('/p/k7Qm2xLp/');
  const shareRef = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => setUrl(window.location.origin + '/p/k7Qm2xLp/'), []);
  React.useEffect(() => { if (created) shareRef.current?.scrollIntoView({ block: 'start' }); }, [created]);
  return (
    <LangProvider lang="bn">
      <main className="app-col">
        <header className="app-top">
          <AppIcon size={28} />
          <span className="cl-wordmark">CreditLens</span>
          <SyntheticBadge variant="mockup" />
        </header>
        <div className="cl-mhead">
          <h1 className="title-bn">আর্থিক পাসপোর্ট</h1>
          <p className="cl-bn cl-muted">কোন তথ্য শেয়ার করবেন বেছে নিন। Choose what to share.</p>
        </div>
        <GroupedList sections={[{
          id: 'f', header: 'শেয়ার করুন · Share',
          rows: PASSPORT_FIELDS.map((f) => ({ id: f.id, title: <span className="cl-bn">{f.bn}</span>, subtitle: f.en, accessory: 'check' as const, selected: fields[f.id], onClick: () => setFields((s) => ({ ...s, [f.id]: !s[f.id] })) })),
          footer: <span className="cl-bn">মূল ফাইল ও ব্যক্তিগত নম্বর কখনো শেয়ার হয় না। Raw files and personal numbers are never shared.</span>,
        }]} />
        <div className="cl-mblock">
          <div className="cl-section-label cl-bn">মেয়াদ · Expires after</div>
          <SegmentedControl size="lg" block label="Link expiry" value={expiry} onChange={setExpiry}
            options={[{ value: '24h', label: <span className="cl-bn">২৪ ঘণ্টা</span> }, { value: '7d', label: <span className="cl-bn">৭ দিন</span> }, { value: '30d', label: <span className="cl-bn">৩০ দিন</span> }]} />
        </div>
        <Button variant="filled" size="lg" block icon={Link2} onClick={() => setCreated(true)}><span className="cl-bn">লিংক তৈরি করুন</span></Button>

        {created && (
          <>
            <div ref={shareRef} style={{ display: 'grid', gap: 'var(--space-4)' }}>
            <h2 className="title-bn">{passportRevoked ? 'শেয়ার বন্ধ' : 'শেয়ার চালু আছে'}</h2>
            <ShareCard url={url} fields={PASSPORT_FIELDS.filter((f) => fields[f.id]).map((f) => f.bn)} expiresAt={passport.expiresAt} views={passport.views}
              state={passportRevoked ? 'revoked' : 'active'} lang="bn" qrSize={196} revokeButton={passportRevoked ? <></> : (
                <CancelButton variant="destructive" idle={{ icon: Ban, label: <span className="cl-bn">প্রত্যাহার</span> }} running={{ label: <span className="cl-bn">প্রত্যাহার হচ্ছে…</span> }}
                  durationMs={3000} cancelLabel="প্রত্যাহার বাতিল করুন · Undo revoke"
                  onStart={() => setRevoking(true)} onCancel={() => setRevoking(false)} onComplete={() => { setRevoking(false); setPassportRevoked(true); }} />
              )} />
            {revoking && <p className="cl-bn app-note">৩ সেকেন্ডের মধ্যে বাতিল করতে পারবেন · You can undo for 3 seconds</p>}
            </div>
            <GroupedList sections={[{
              id: 'log', header: 'কে দেখেছে · Access log',
              rows: passport.accessLog.map((a, i) => ({ id: 'a' + i, title: a.viewer, subtitle: `${formatDate(a.at)} · ${a.at.slice(11, 16)}`, value: <span className="cl-bn">দেখেছে</span> })),
            }]} />
            <Link href="/p/k7Qm2xLp" className="cl-link">Open the lender view</Link>
          </>
        )}
      </main>
    </LangProvider>
  );
}
