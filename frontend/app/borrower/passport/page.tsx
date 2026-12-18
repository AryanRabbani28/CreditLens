'use client';
import * as React from 'react';
import { Ban, Link2 } from 'lucide-react';
import { formatDateTime, formatNumber, LangProvider } from '@/components/creditlens/util';
import { AppIcon } from '@/components/creditlens/chrome';
import { Button, SegmentedControl, SyntheticBadge } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { Banner } from '@/components/creditlens/feedback';
import { ShareCard } from '@/components/creditlens/passport';
import { CancelButton } from '@/components/app/CancelButton';
import { useCreateShare, usePassportShares, useRevokeShare } from '@/lib/data/hooks';
import type { PassportExpiry, PassportField, PassportShare, PassportShareCreated } from '@/lib/data/types';
import { PASSPORT_FIELDS } from '@/lib/mock';

const BORROWER = 'rina'; // the borrower app is Rina's phone in the demo

const STATUS: Record<PassportShare['status'], string> = { active: 'চালু · Active', expired: 'মেয়াদ শেষ · Expired', revoked: 'প্রত্যাহার করা · Revoked' };
const fieldNames = (ids: PassportField[]) => PASSPORT_FIELDS.filter((f) => ids.includes(f.id)).map((f) => f.bn);

export default function Passport() {
  const [fields, setFields] = React.useState(() => Object.fromEntries(PASSPORT_FIELDS.map((f) => [f.id, f.on])) as Record<PassportField, boolean>);
  const [expiry, setExpiry] = React.useState<PassportExpiry>('7d');
  const [created, setCreated] = React.useState<PassportShareCreated | null>(null); // the token lives only here, for this visit
  const [revoking, setRevoking] = React.useState(false);
  const shares = usePassportShares(BORROWER);
  const create = useCreateShare(BORROWER);
  const revoke = useRevokeShare(BORROWER);
  const shareRef = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => { if (created) shareRef.current?.scrollIntoView({ block: 'start' }); }, [created]);

  const chosen = PASSPORT_FIELDS.filter((f) => fields[f.id]).map((f) => f.id);
  const url = created ? `${window.location.origin}/p/#${created.token}` : '';
  const live = created && (shares.data?.find((s) => s.id === created.id) ?? created); // views and status refresh every 5 s
  const others = (shares.data ?? []).filter((s) => s.id !== created?.id);
  const makeLink = () => create.mutate({ fields: chosen, expiresIn: expiry }, { onSuccess: setCreated });

  return (
    <LangProvider lang="bn">
      <main className="app-col">
        <header className="app-top">
          <AppIcon size={28} />
          <span className="cl-wordmark">CreditLens</span>
          <SyntheticBadge variant="synthetic" />
        </header>
        <div className="cl-mhead">
          <h1 className="title-bn">আর্থিক পাসপোর্ট</h1>
          <p className="cl-bn cl-muted">কোন তথ্য শেয়ার করবেন বেছে নিন। Choose what to share.</p>
        </div>
        <GroupedList sections={[{
          id: 'f', header: 'শেয়ার করুন · Share',
          rows: PASSPORT_FIELDS.map((f) => ({ id: f.id, title: <span className="cl-bn">{f.bn}</span>, subtitle: f.en, accessory: 'check' as const, selected: fields[f.id], onClick: () => setFields((s) => ({ ...s, [f.id]: !s[f.id] })) })),
          footer: <span className="cl-bn">মূল ফাইল, ফোন ও অ্যাকাউন্ট নম্বর কখনো শেয়ার হয় না। Raw files, phone and account numbers are never shared.</span>,
        }]} />
        <div className="cl-mblock">
          <div className="cl-section-label cl-bn">মেয়াদ · Expires after</div>
          <SegmentedControl size="lg" block label="Link expiry" value={expiry} onChange={setExpiry}
            options={[{ value: '24h', label: <span className="cl-bn">২৪ ঘণ্টা</span> }, { value: '7d', label: <span className="cl-bn">৭ দিন</span> }, { value: '30d', label: <span className="cl-bn">৩০ দিন</span> }]} />
        </div>
        <Button variant="filled" size="lg" block icon={Link2} onClick={makeLink} disabled={chosen.length === 0 || create.isPending}>
          <span className="cl-bn">{create.isPending ? 'লিংক তৈরি হচ্ছে…' : 'লিংক তৈরি করুন'}</span>
        </Button>
        {chosen.length === 0 && <p className="cl-bn app-note">অন্তত একটি তথ্য বেছে নিন · Choose at least one item</p>}
        {create.error && <Banner tone="critical" title="লিংক তৈরি করা যায়নি · Couldn't make the link">{create.error.message}</Banner>}

        {created && live && (
          <>
            <div ref={shareRef} style={{ display: 'grid', gap: 'var(--space-4)' }}>
              <h2 className="title-bn">{live.status === 'active' ? 'শেয়ার চালু আছে' : 'শেয়ার বন্ধ'}</h2>
              <ShareCard url={url} fields={fieldNames(created.fields)} expiresAt={live.expiresAt} views={live.views} state={live.status} lang="bn" qrSize={196}
                onCopy={() => navigator.clipboard?.writeText(url)} onPrint={() => window.print()}
                revokeButton={live.status !== 'active' ? <></> : (
                  <CancelButton variant="destructive" idle={{ icon: Ban, label: <span className="cl-bn">প্রত্যাহার</span> }} running={{ label: <span className="cl-bn">প্রত্যাহার হচ্ছে…</span> }}
                    durationMs={3000} cancelLabel="প্রত্যাহার বাতিল করুন · Undo revoke"
                    onStart={() => setRevoking(true)} onCancel={() => setRevoking(false)} onComplete={() => { setRevoking(false); revoke.mutate(created.id); }} />
                )} />
              {revoking && <p className="cl-bn app-note">৩ সেকেন্ডের মধ্যে বাতিল করতে পারবেন · You can undo for 3 seconds</p>}
              {revoke.error && <Banner tone="critical" title="প্রত্যাহার করা যায়নি · Couldn't revoke">{revoke.error.message}</Banner>}
              <p className="cl-bn app-note">লিংকটি শুধু এখনই দেখানো হচ্ছে; পরে আবার দেখা যাবে না। This link is shown only now; make a new one if you lose it.</p>
            </div>
            <GroupedList sections={[{
              id: 'log', header: 'কে দেখেছে · Access log',
              rows: live.accessLog.length
                ? live.accessLog.map((a, i) => ({ id: 'a' + i, title: <span className="cl-bn">দেখা হয়েছে · Viewed</span>, subtitle: formatDateTime(a.at, 'bn') }))
                : [{ id: 'none', title: <span className="cl-bn">এখনও কেউ দেখেনি · No views yet</span> }],
            }]} />
            <a href={url} target="_blank" rel="noopener noreferrer" className="cl-link">ঋণদাতার দৃশ্য খুলুন · Open the lender view</a>
          </>
        )}

        {shares.error && <Banner tone="critical" title="আগের লিংক লোড করা যায়নি · Couldn't load your links" action={<Button onClick={() => shares.refetch()}>আবার চেষ্টা করুন</Button>}>{shares.error.message}</Banner>}
        {others.length > 0 && (
          <GroupedList sections={[{
            id: 'shares', header: 'আপনার আগের লিংক · Your earlier links',
            rows: others.map((s) => ({
              id: s.id,
              title: <span className="cl-bn">{STATUS[s.status]} · {formatNumber(s.views, 'bn')} বার দেখা</span>,
              subtitle: <span className="cl-bn">{fieldNames(s.fields).join(', ')} · মেয়াদ {formatDateTime(s.expiresAt, 'bn')}</span>,
              value: s.status === 'active'
                ? <Button variant="destructive" size="sm" icon={Ban} disabled={revoke.isPending} onClick={() => revoke.mutate(s.id)}><span className="cl-bn">প্রত্যাহার</span></Button>
                : undefined,
            })),
            footer: <span className="cl-bn">আগের লিংকের QR আর দেখানো যায় না; দরকার হলে নতুন লিংক তৈরি করুন। Earlier QR codes can't be shown again.</span>,
          }]} />
        )}
      </main>
    </LangProvider>
  );
}
