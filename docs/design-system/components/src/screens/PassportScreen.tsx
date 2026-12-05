// /borrower/passport and /p/[token] — Bangla-first phone screens (tour step 10).
import * as React from 'react';
import { ShieldCheck, Link2, Lock } from 'lucide-react';
import { cx, formatBDT, formatDate, LangProvider, PrivacyProvider } from '../util';
import { Button, ProvenanceTag, SegmentedControl } from '../core';
import { GroupedList } from '../data';
import { ShareCard } from '../passport';
import { passport } from '../fixtures';

function Phone({ label, children, dark }: { label: string; children: React.ReactNode; dark?: boolean }) {
  return (
    <figure className="cl-phonewrap">
      <div className={cx('cl-phone', dark && 'is-dark')}>
        <div className="cl-phone__status"><span>9:41</span><span className="cl-phone__island" aria-hidden /><span>4G</span></div>
        <div className="cl-phone__screen">{children}</div>
      </div>
      <figcaption className="cl-phonewrap__cap">{label}</figcaption>
    </figure>
  );
}

const FIELDS = [
  { id: 'income', bn: 'আয়ের সারাংশ', en: 'Income summary', on: true },
  { id: 'lean', bn: 'কম আয়ের সপ্তাহ', en: 'Lean weeks', on: true },
  { id: 'oblig', bn: 'চলমান ঋণ', en: 'Existing obligations', on: true },
  { id: 'history', bn: 'কিস্তি পরিশোধের ইতিহাস', en: 'Repayment history', on: true },
  { id: 'identity', bn: 'পরিচয়ের মূল তথ্য', en: 'Identity basics (name, area)', on: false },
];

export interface PassportScreenProps { /** State of the public page in the third phone. */ publicState?: 'valid' | 'revoked' | 'expired' | 'invalid' }
export function PassportScreen({ publicState = 'valid' }: PassportScreenProps) {
  const [fields, setFields] = React.useState(() => Object.fromEntries(FIELDS.map((f) => [f.id, f.on])));
  const [expiry, setExpiry] = React.useState<'24h' | '7d' | '30d'>('7d');
  const [pub, setPub] = React.useState(publicState);
  const [share, setShare] = React.useState<'active' | 'revoked'>('active');
  return (
    <PrivacyProvider defaultEnabled={false}><LangProvider lang="bn">
      <div className="cl-phones">
        <Phone label="1 · Borrower chooses what to share · /borrower/passport">
          <div className="cl-mhead">
            <h1 className="title-bn">আর্থিক পাসপোর্ট</h1>
            <p className="cl-bn cl-muted">কোন তথ্য শেয়ার করবেন বেছে নিন। Choose what to share.</p>
          </div>
          <GroupedList sections={[{
            id: 'f', header: 'শেয়ার করুন · Share',
            rows: FIELDS.map((f) => ({ id: f.id, title: <span className="cl-bn">{f.bn}</span>, subtitle: f.en, accessory: 'check' as const, selected: fields[f.id], onClick: () => setFields((s) => ({ ...s, [f.id]: !s[f.id] })) })),
            footer: <span className="cl-bn">মূল ফাইল ও ব্যক্তিগত নম্বর কখনো শেয়ার হয় না। Raw files and personal numbers are never shared.</span>,
          }]} />
          <div className="cl-mblock">
            <div className="cl-section-label cl-bn">মেয়াদ · Expires after</div>
            <SegmentedControl size="lg" block label="Link expiry" value={expiry} onChange={setExpiry}
              options={[{ value: '24h', label: <span className="cl-bn">২৪ ঘণ্টা</span> }, { value: '7d', label: <span className="cl-bn">৭ দিন</span> }, { value: '30d', label: <span className="cl-bn">৩০ দিন</span> }]} />
          </div>
          <div className="cl-mblock">
            <Button variant="filled" size="lg" block icon={Link2}><span className="cl-bn">লিংক তৈরি করুন</span></Button>
          </div>
        </Phone>

        <Phone label="2 · Link and QR, access log, revoke">
          <div className="cl-mhead"><h1 className="title-bn">শেয়ার চালু আছে</h1></div>
          <div className="cl-mblock">
            <ShareCard url={passport.url} fields={passport.fieldsBn} expiresAt={passport.expiresAt} views={passport.views} state={share} lang="bn" qrSize={196}
              onRevoke={() => setShare('revoked')} />
          </div>
          <GroupedList sections={[{
            id: 'log', header: 'কে দেখেছে · Access log',
            rows: passport.accessLog.map((a, i) => ({ id: 'a' + i, title: a.viewer, subtitle: `${formatDate(a.at)} · ${a.at.slice(11, 16)}`, value: <span className="cl-bn">দেখেছে</span> })),
          }]} />
        </Phone>

        <div className="cl-phonecol">
          <Phone label="3 · What the lender sees · /p/k7Qm2xLp">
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
          </Phone>
          <SegmentedControl size="sm" label="Public page state" value={pub} onChange={setPub}
            options={[{ value: 'valid', label: 'Valid' }, { value: 'revoked', label: 'Revoked' }, { value: 'expired', label: 'Expired' }, { value: 'invalid', label: 'Invalid' }]} />
        </div>
      </div>
    </LangProvider></PrivacyProvider>
  );
}
