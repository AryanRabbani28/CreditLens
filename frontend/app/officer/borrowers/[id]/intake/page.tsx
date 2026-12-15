'use client';
import * as React from 'react';
import { useParams } from 'next/navigation';
import { Check, Circle, CircleCheck, FileCheck2, FileText, Upload } from 'lucide-react';
import { formatBDT, formatDate, T, useLang } from '@/components/creditlens/util';
import { Button, ProvenanceTag, SegmentedControl, TextField } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { LedgerPhotoViewer } from '@/components/creditlens/evidence';
import { Banner } from '@/components/creditlens/feedback';
import { ledger, type LedgerEntry } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { SelectField } from '@/components/app/SelectField';
import { useCreateDeclaration, useDeclarations, useGiveConsent, useUploadStatement } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { Declaration, DeclarationInput } from '@/lib/data/types';

const TYPES: Record<LedgerEntry['type'], string> = { income: 'Income', expense: 'Expense', credit_given: 'Credit given', repayment_received: 'Repayment received' };
const toLatin = (s: string) => s.replace(/[০-৯]/g, (d) => String('০১২৩৪৫৬৭৮৯'.indexOf(d)));
const CONSENT = [
  { en: 'What is collected: your bKash statements, photos of your paper ledger, and the household income and the household and business costs you tell us.', bn: 'কী সংগ্রহ করা হবে: আপনার বিকাশ স্টেটমেন্ট, হালখাতার ছবি এবং আপনার বলা পরিবারের আয় এবং সংসার ও ব্যবসার খরচ।' },
  { en: 'Why: to estimate what weekly instalment you can repay.', bn: 'কেন: সাপ্তাহিক কিস্তি কত দিতে পারবেন তা অনুমান করতে।' },
  { en: 'Who sees it: the loan officer at this branch. You decide whether another lender sees a summary, through your Passport.', bn: 'কে দেখবে: এই শাখার ঋণ কর্মকর্তা। অন্য ঋণদাতা সারাংশ দেখবেন কিনা তা আপনি পাসপোর্টে ঠিক করবেন।' },
  { en: 'How to revoke: tell the officer or use the Passport screen at any time.', bn: 'কীভাবে প্রত্যাহার করবেন: যেকোনো সময় কর্মকর্তাকে জানান বা পাসপোর্ট পাতা ব্যবহার করুন।' },
];

type Pair = readonly [en: string, bn: string];
const UPLOAD_ERRORS: Record<string, Pair> = {
  PASSWORD_REQUIRED: ['This statement needs a password. Enter it and try again.', 'এই স্টেটমেন্টের পাসওয়ার্ড লাগবে। পাসওয়ার্ড দিয়ে আবার চেষ্টা করুন।'],
  WRONG_PASSWORD: ['The password is wrong. Enter it again.', 'পাসওয়ার্ড ভুল। আবার দিন।'],
  UNREADABLE_PDF: ["This file couldn't be read as a PDF.", 'এই ফাইলটি পিডিএফ হিসেবে পড়া যায়নি।'],
  UNRECOGNISED_LAYOUT: ["This doesn't look like a bKash statement we can read.", 'এটি আমাদের পড়ার মতো বিকাশ স্টেটমেন্ট বলে মনে হচ্ছে না।'],
  UNREADABLE_ROW: ['A row in the statement could not be read.', 'স্টেটমেন্টের একটি সারি পড়া যায়নি।'],
  TOO_MANY_PAGES: ['The statement has too many pages. Upload a shorter period.', 'স্টেটমেন্টে পৃষ্ঠা অনেক বেশি। কম সময়ের স্টেটমেন্ট দিন।'],
  RENDER_FAILED: ["A statement page couldn't be prepared for viewing. Try again.", 'স্টেটমেন্টের একটি পৃষ্ঠা দেখানোর জন্য তৈরি করা যায়নি। আবার চেষ্টা করুন।'],
  FILE_TOO_LARGE: ['The file is larger than 10 MB.', 'ফাইলটি ১০ এমবির বেশি বড়।'],
  UNSUPPORTED_FILE: ['Upload a bKash statement PDF.', 'বিকাশ স্টেটমেন্টের পিডিএফ দিন।'],
  DUPLICATE_DOCUMENT: ['This statement was already uploaded.', 'এই স্টেটমেন্ট আগেই আপলোড করা হয়েছে।'],
  CONSENT_REQUIRED: ["Record the borrower's consent first.", 'আগে ঋণগ্রহীতার সম্মতি নথিভুক্ত করুন।'],
  NETWORK_ERROR: ["The CreditLens server didn't respond. Check your connection, then try again.", 'CreditLens সার্ভার থেকে সাড়া পাওয়া যায়নি। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।'],
};
const UPLOAD_FALLBACK: Pair = ["Couldn't read the statement. Try again.", 'স্টেটমেন্ট পড়া যায়নি। আবার চেষ্টা করুন।'];

const KINDS: Record<Declaration['kind'], Pair> = {
  household_expense: ['Household expenses', 'সংসারের খরচ'],
  business_expense: ['Business expenses', 'ব্যবসার খরচ'],
  obligation: ['Existing loan', 'বিদ্যমান ঋণ'],
  other_income: ['Other household income', 'পরিবারের অন্যান্য আয়'],
};
const FREQS: Record<Declaration['frequency'], Pair> = { weekly: ['weekly', 'সাপ্তাহিক'], monthly: ['monthly', 'মাসিক'] };
const EARNERS: Record<NonNullable<Declaration['earner']>, Pair> = { spouse: ['Spouse', 'স্বামী/স্ত্রী'], child: ['Child', 'সন্তান'], parent: ['Parent', 'বাবা/মা'], other: ['Other', 'অন্য'] };
const SOURCES: Record<NonNullable<Declaration['source']>, Pair> = { wage: ['Wage', 'মজুরি'], remittance: ['Remittance', 'রেমিট্যান্স'], allowance: ['Allowance', 'ভাতা'], other: ['Other', 'অন্য'] };

export default function Intake() {
  const { id } = useParams<{ id: string }>();
  const lang = useLang();
  const t = (p: Pair) => (lang === 'bn' ? p[1] : p[0]);
  const [consent, setConsent] = React.useState(false);
  const [by, setBy] = React.useState<'borrower' | 'officer'>('borrower');
  const giveConsent = useGiveConsent(id);
  const recorded = giveConsent.data;
  // statements
  const [file, setFile] = React.useState<File>();
  const [password, setPassword] = React.useState('');
  const statement = useUploadStatement(id);
  // ledger
  const [entries, setEntries] = React.useState<LedgerEntry[]>(ledger.entries);
  const [activeId, setActiveId] = React.useState<string | undefined>('l2');
  const [added, setAdded] = React.useState(0);
  const [date, setDate] = React.useState('2026-12-04');
  const [amount, setAmount] = React.useState('');
  const [type, setType] = React.useState<LedgerEntry['type']>('income');
  const [note, setNote] = React.useState('');
  const [photoName, setPhotoName] = React.useState('');
  // declarations
  const declarations = useDeclarations(id);
  const createDecl = useCreateDeclaration(id);
  const [dKind, setDKind] = React.useState<Declaration['kind']>('household_expense');
  const [dAmount, setDAmount] = React.useState('');
  const [dFreq, setDFreq] = React.useState<Declaration['frequency']>('weekly');
  const [dLender, setDLender] = React.useState('');
  const [dRemaining, setDRemaining] = React.useState('');
  const [dEarner, setDEarner] = React.useState<NonNullable<Declaration['earner']>>('spouse');
  const [dSource, setDSource] = React.useState<NonNullable<Declaration['source']>>('wage');

  const readStatement = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || statement.isPending) return;
    // The password lives only in this local const for the duration of the call; the field state is cleared first.
    const pw = password;
    setPassword('');
    await statement.upload(file, pw || undefined);
  };
  const uploadError = statement.error
    ? t(statement.error instanceof ApiError ? (UPLOAD_ERRORS[statement.error.code] ?? UPLOAD_FALLBACK) : UPLOAD_FALLBACK)
    : undefined;
  const warningText = (w: { code: string; page?: number; rowIndex?: number }) => {
    const at = w.page !== undefined && w.rowIndex !== undefined ? { page: w.page, row: w.rowIndex + 1 } : undefined;
    switch (w.code) {
      case 'balance_inconsistency':
        return lang === 'bn' ? `${at?.page} নম্বর পৃষ্ঠার ${at?.row} নম্বর সারিতে চলতি ব্যালান্স মিলছে না` : `Running balance does not add up on page ${at?.page}, row ${at?.row}`;
      case 'possible_duplicate':
        return lang === 'bn' ? `আগের স্টেটমেন্টের সারির সম্ভাব্য ডুপ্লিকেট, পৃষ্ঠা ${at?.page}, সারি ${at?.row}। কর্মকর্তা মিলানো পাতায় নিশ্চিত করবেন।` : `Possible duplicate of an earlier statement row, page ${at?.page}, row ${at?.row}. The officer confirms on the Reconcile screen.`;
      case 'totals_mismatch':
        return lang === 'bn' ? 'স্টেটমেন্টের মোট যোগফল সারিগুলোর সাথে মিলছে না।' : "The statement's totals don't match its rows.";
      case 'pii_name_not_found':
        return lang === 'bn' ? 'স্টেটমেন্টে নাম খুঁজে পাওয়া যায়নি, তাই নাম ঢাকা যাবে না।' : "The account holder's name wasn't found on the statement, so it can't be masked.";
      default:
        return w.code;
    }
  };

  const amountOk = /^\d+(\.\d{1,2})?$/.test(dAmount) && Number(dAmount) > 0;
  const remainingOk = /^\d+$/.test(dRemaining) && Number(dRemaining) >= 1;
  const canAddDecl = amountOk && !createDecl.isPending
    && (dKind !== 'obligation' || (dLender.trim() !== '' && remainingOk));
  const addDecl = (e: React.FormEvent) => {
    e.preventDefault();
    if (!canAddDecl) return;
    // Only the fields valid for the kind: the backend rejects extra keys.
    const base = { kind: dKind, amount: Number(dAmount), frequency: dFreq, declaredBy: by };
    const input: DeclarationInput = dKind === 'obligation' ? { ...base, lender: dLender.trim(), remainingInstalments: Number(dRemaining) }
      : dKind === 'other_income' ? { ...base, earner: dEarner, source: dSource } : base;
    createDecl.mutate(input, { onSuccess: () => { setDAmount(''); setDLender(''); setDRemaining(''); } });
  };
  const declTitle = (d: Declaration) => {
    const k = t(KINDS[d.kind]);
    if (d.kind === 'obligation') return `${k} · ${d.lender} · ${d.remainingInstalments} ${t(['left', 'বাকি'])}`;
    if (d.kind === 'other_income') return `${k} · ${d.earner ? t(EARNERS[d.earner]) : ''} · ${d.source ? t(SOURCES[d.source]) : ''}`;
    return k;
  };

  const amountNum = Number(amount);
  const canSave = !!date && amount !== '' && Number.isFinite(amountNum) && amountNum > 0;
  const save = (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSave) return;
    const n = entries.length + 1;
    setEntries([...entries, { id: 'n' + n, n, date, amount: amountNum, type, note, marker: { x: 0.105, y: Math.min(0.255 + (n - 1) * 0.1, 0.95) } }]);
    setActiveId('n' + n);
    setAdded(added + 1);
    setAmount('');
    setNote('');
  };

  const steps = [
    { label: 'Consent', done: !!recorded },
    { label: 'Statements', done: !!statement.data },
    { label: 'Ledger photos', done: added > 0 },
    { label: 'Declarations', done: (declarations.data?.length ?? 0) > 0 },
  ];
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>{'Consent & intake'}</T></h1>
          <p className="cl-pagehead__sub">{t(['Record consent, read the bKash statement, and add what the borrower declares.', 'সম্মতি নথিভুক্ত করুন, বিকাশ স্টেটমেন্ট পড়ুন এবং ঋণগ্রহীতার ঘোষণা যোগ করুন।'])}</p>
        </div>
      </div>
      <ul className="app-steps" aria-label="Intake progress">
        {steps.map((s) => <li key={s.label} className={s.done ? 'is-done' : undefined}>{s.done ? <CircleCheck size={16} strokeWidth={2} /> : <Circle size={16} strokeWidth={2} />}{s.label}{s.done && <span className="cl-sr"> done</span>}</li>)}
      </ul>

      <Card title="1 · Consent" subtitle="Read this with the borrower in plain words, in English or Bangla.">
        <div className="app-form">
          {CONSENT.map((c) => (
            <div key={c.en}>
              <p className="app-note">{c.en}</p>
              <p className="cl-bn app-bn">{c.bn}</p>
            </div>
          ))}
          <label className="app-row" style={{ alignItems: 'center' }}>
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
            <span className="cl-strong">The borrower understands and agrees <span className="cl-bn">· সম্মতি দিচ্ছি</span></span>
          </label>
          <SegmentedControl label="Who gave consent" value={by} onChange={setBy}
            options={[{ value: 'borrower', label: 'Borrower' }, { value: 'officer', label: 'Officer on borrower’s behalf' }]} />
          <div>
            <Button variant="filled" icon={Check} disabled={!consent || giveConsent.isPending || !!recorded} onClick={() => giveConsent.mutate({ scope: 'statements', givenBy: by })}>
              {giveConsent.isPending ? t(['Recording consent…', 'সম্মতি নথিভুক্ত হচ্ছে…']) : t(['Record consent', 'সম্মতি নথিভুক্ত করুন'])}
            </Button>
          </div>
          {recorded && <Banner tone="positive" title={t(['Consent recorded', 'সম্মতি নথিভুক্ত হয়েছে'])}>{formatDate(recorded.givenAt, { lang })} · {recorded.givenBy === 'borrower' ? t(['given by the borrower', 'ঋণগ্রহীতা দিয়েছেন']) : t(['given by the officer on the borrower’s behalf', 'ঋণগ্রহীতার পক্ষে কর্মকর্তা দিয়েছেন'])}</Banner>}
          {giveConsent.error && <Banner tone="critical" title={t(["Couldn't record consent", 'সম্মতি নথিভুক্ত করা যায়নি'])}>{t(giveConsent.error instanceof ApiError && giveConsent.error.code === 'NETWORK_ERROR' ? UPLOAD_ERRORS.NETWORK_ERROR : ['Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।'])}</Banner>}
        </div>
      </Card>

      {!recorded && <Banner tone="info" title="Record consent to continue">Statements, ledger photos and declarations stay locked until consent is recorded.</Banner>}

      <fieldset className="app-fieldset" disabled={!recorded}>
        <Card title="2 · Mobile-money statement" subtitle={t(['bKash statement PDF. The password is sent once with the upload and never stored.', 'বিকাশ স্টেটমেন্টের পিডিএফ। পাসওয়ার্ড আপলোডের সময় একবারই পাঠানো হয়, কখনো সংরক্ষণ করা হয় না।'])}>
          <form className="app-form" onSubmit={readStatement}>
            <label className="app-drop">
              <Upload size={22} strokeWidth={1.75} />
              <span>{file?.name || t(['Choose a bKash statement (PDF)', 'বিকাশ স্টেটমেন্ট বেছে নিন (পিডিএফ)'])}</span>
              <input type="file" accept=".pdf" onChange={(e) => { setFile(e.target.files?.[0]); statement.reset(); }} />
            </label>
            <TextField type="password" label={t(['Statement password', 'স্টেটমেন্টের পাসওয়ার্ড'])} hint={t(['Sent once with the upload, never stored', 'আপলোডের সময় একবার পাঠানো হয়, সংরক্ষণ করা হয় না'])} autoComplete="off" value={password} onChange={(e) => setPassword(e.target.value)} />
            <div>
              <Button type="submit" variant="filled" icon={FileText} disabled={!file || statement.isPending}>
                {statement.isPending ? t(['Reading statement…', 'স্টেটমেন্ট পড়া হচ্ছে…']) : t(['Read statement', 'স্টেটমেন্ট পড়ুন'])}
              </Button>
            </div>
            {uploadError && <Banner tone="critical" title={t(["Couldn't read the statement", 'স্টেটমেন্ট পড়া যায়নি'])}>{uploadError}</Banner>}
            {statement.data && (
              <>
                <Banner tone="positive" icon={FileCheck2} title={t(['Statement read', 'স্টেটমেন্ট পড়া হয়েছে'])}>
                  {statement.data.pageCount} {t(['pages', 'পৃষ্ঠা'])} · {statement.data.rowCount} {t(['rows', 'সারি'])} · {formatDate(statement.data.dateFrom, { lang, short: true })} – {formatDate(statement.data.dateTo, { lang })}
                </Banner>
                {statement.data.warnings.length > 0 && (
                  <Banner tone="warning" title={lang === 'bn' ? `${statement.data.warnings.length}টি সতর্কতা` : `${statement.data.warnings.length} ${statement.data.warnings.length === 1 ? 'warning' : 'warnings'}`}>
                    {statement.data.warnings.map((w, i) => <div key={i}>{warningText(w)}</div>)}
                  </Banner>
                )}
              </>
            )}
          </form>
        </Card>

        {/* ponytail: still on the fixture; moves to the data layer when the ledger-photo endpoints exist. */}
        <Card title="3 · Halkhata (paper ledger)" subtitle="Type what the page says. The photo is evidence of what was written.">
          <div className="cl-grid cl-grid--1-1">
            <div className="app-form">
              <LedgerPhotoViewer entries={entries} activeId={activeId} onSelect={(e) => setActiveId(e.id)} height={420} />
              <label className="app-drop">
                <span>{photoName || 'Take or upload photo'}</span>
                <input type="file" accept="image/*" capture="environment" onChange={(e) => setPhotoName(e.target.files?.[0]?.name ?? '')} />
              </label>
            </div>
            <div className="app-form">
              <form className="app-form" onSubmit={save}>
                <TextField type="date" label="Date" value={date} onChange={(e) => setDate(e.target.value)} />
                <TextField label="Amount" inputMode="decimal" suffix="BDT" placeholder="0" value={amount} onChange={(e) => setAmount(toLatin(e.target.value))} hint="Bangla digits are accepted" />
                <SelectField label="Type" value={type} onChange={(e) => setType(e.target.value as LedgerEntry['type'])}>
                  {Object.entries(TYPES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </SelectField>
                <TextField label="Note" value={note} onChange={(e) => setNote(e.target.value)} />
                <div><Button type="submit" variant="filled" icon={Check} disabled={!canSave}>Save entry</Button></div>
              </form>
              <p className="app-note">A photo shows what was written, not that it is true.</p>
              <GroupedList sections={[{ id: 'e', header: `Entries · ${entries.length}`, rows: entries.map((e) => ({
                id: e.id, selected: e.id === activeId, onClick: () => setActiveId(e.id),
                title: `${TYPES[e.type]} · ${formatBDT(e.amount)}`,
                subtitle: <>{formatDate(e.date, { short: true })}{e.note && <> · <span className="cl-bn">{e.note}</span></>}</>,
                value: <ProvenanceTag kind="declared" source="paper ledger" />,
              })) }]} />
            </div>
          </div>
        </Card>

        <Card title="4 · Declarations" subtitle="What the borrower told us. Declared, not verified.">
          {declarations.isPending ? (
            <div className="cl-skeleton-rows" role="status" aria-busy="true">
              <span className="cl-sr-only">{t(['Loading declarations…', 'ঘোষণা লোড হচ্ছে…'])}</span>
              <span className="cl-skeleton" /><span className="cl-skeleton" />
            </div>
          ) : declarations.error ? (
            <Banner tone="critical" title={t(["Couldn't load declarations", 'ঘোষণা লোড করা যায়নি'])} action={<Button onClick={() => declarations.refetch()}>{t(['Try again', 'আবার চেষ্টা করুন'])}</Button>}>
              {t(declarations.error instanceof ApiError && declarations.error.code === 'NETWORK_ERROR' ? UPLOAD_ERRORS.NETWORK_ERROR : ['Something went wrong on our side. Try again in a moment.', 'আমাদের দিকে একটি সমস্যা হয়েছে। একটু পরে আবার চেষ্টা করুন।'])}
            </Banner>
          ) : declarations.data.length === 0 ? (
            <p className="app-note">{t(['No declarations yet.', 'এখনো কোনো ঘোষণা নেই।'])}</p>
          ) : (
            <GroupedList variant="plain" sections={[{ id: 'd', rows: declarations.data.map((d) => ({
              id: d.id,
              title: `${declTitle(d)} · ${formatBDT(d.amount, { lang })} ${t(FREQS[d.frequency])}`,
              subtitle: `${t(d.declaredBy === 'borrower' ? ['Declared by borrower', 'ঋণগ্রহীতা ঘোষণা করেছেন'] : ['Declared by officer', 'কর্মকর্তা ঘোষণা করেছেন'])} · ${formatDate(d.declaredAt, { lang })}`,
              value: <ProvenanceTag kind="declared" source={d.declaredBy} />,
            })) }]} />
          )}
          <form className="app-form" onSubmit={addDecl}>
            <SelectField label={t(['Kind', 'ধরন'])} value={dKind} onChange={(e) => setDKind(e.target.value as Declaration['kind'])}>
              {Object.entries(KINDS).map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
            </SelectField>
            <TextField label={t(['Amount', 'পরিমাণ'])} inputMode="decimal" suffix="BDT" placeholder="0" value={dAmount} onChange={(e) => setDAmount(toLatin(e.target.value))}
              hint={t(['Bangla digits are accepted', 'বাংলা সংখ্যা চলবে'])} error={dAmount !== '' && !amountOk ? t(['Enter an amount above 0, up to 2 decimals', '০-র বেশি পরিমাণ দিন, দশমিকের পর সর্বোচ্চ ২ ঘর']) : undefined} />
            <SelectField label={t(['Frequency', 'কত দিন পরপর'])} value={dFreq} onChange={(e) => setDFreq(e.target.value as Declaration['frequency'])}>
              {Object.entries(FREQS).map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
            </SelectField>
            {dKind === 'obligation' && (
              <>
                <TextField label={t(['Lender', 'ঋণদাতা'])} maxLength={100} value={dLender} onChange={(e) => setDLender(e.target.value)} />
                <TextField label={t(['Remaining instalments', 'বাকি কিস্তি'])} inputMode="numeric" value={dRemaining} onChange={(e) => setDRemaining(toLatin(e.target.value))}
                  error={dRemaining !== '' && !remainingOk ? t(['Enter a whole number, 1 or more', '১ বা তার বেশি পূর্ণ সংখ্যা দিন']) : undefined} />
              </>
            )}
            {dKind === 'other_income' && (
              <>
                <SelectField label={t(['Earner', 'কে আয় করেন'])} value={dEarner} onChange={(e) => setDEarner(e.target.value as NonNullable<Declaration['earner']>)}>
                  {Object.entries(EARNERS).map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
                </SelectField>
                <SelectField label={t(['Source', 'উৎস'])} value={dSource} onChange={(e) => setDSource(e.target.value as NonNullable<Declaration['source']>)}>
                  {Object.entries(SOURCES).map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
                </SelectField>
              </>
            )}
            {createDecl.error && (
              <Banner tone="critical" title={t(["Couldn't save the declaration", 'ঘোষণা সংরক্ষণ করা যায়নি'])}>
                {createDecl.error instanceof ApiError && createDecl.error.status === 422 ? createDecl.error.message : t(['Something went wrong. Try again.', 'কিছু একটা সমস্যা হয়েছে। আবার চেষ্টা করুন।'])}
              </Banner>
            )}
            <div><Button type="submit" variant="filled" icon={Check} disabled={!canAddDecl}>{createDecl.isPending ? t(['Saving…', 'সংরক্ষণ হচ্ছে…']) : t(['Add declaration', 'ঘোষণা যোগ করুন'])}</Button></div>
          </form>
        </Card>
      </fieldset>
    </>
  );
}

