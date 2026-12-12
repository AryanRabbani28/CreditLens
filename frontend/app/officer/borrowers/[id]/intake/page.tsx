'use client';
import * as React from 'react';
import { Check, Circle, CircleCheck, FileCheck2, FileText, Upload } from 'lucide-react';
import { formatBDT, formatDate, T } from '@/components/creditlens/util';
import { Button, ProvenanceTag, SegmentedControl, TextField } from '@/components/creditlens/core';
import { GroupedList } from '@/components/creditlens/data';
import { LedgerPhotoViewer } from '@/components/creditlens/evidence';
import { Banner } from '@/components/creditlens/feedback';
import { ledger, rina, type LedgerEntry } from '@/components/creditlens/fixtures';
import { Card } from '@/components/creditlens/screens/shared';
import { RinaGate } from '@/components/app/RinaOnly';
import { CancelButton } from '@/components/app/CancelButton';
import { SelectField } from '@/components/app/SelectField';
import { declarations, parseSummary } from '@/lib/mock';

const TYPES: Record<LedgerEntry['type'], string> = { income: 'Income', expense: 'Expense', credit_given: 'Credit given', repayment_received: 'Repayment received' };
const toLatin = (s: string) => s.replace(/[০-৯]/g, (d) => String('০১২৩৪৫৬৭৮৯'.indexOf(d)));
const CONSENT = [
  { en: 'What is collected: your bKash statements, photos of your paper ledger, and the household income and the household and business costs you tell us.', bn: 'কী সংগ্রহ করা হবে: আপনার বিকাশ স্টেটমেন্ট, হালখাতার ছবি এবং আপনার বলা পরিবারের আয় এবং সংসার ও ব্যবসার খরচ।' },
  { en: 'Why: to estimate what weekly instalment you can repay.', bn: 'কেন: সাপ্তাহিক কিস্তি কত দিতে পারবেন তা অনুমান করতে।' },
  { en: 'Who sees it: the loan officer at this branch. You decide whether another lender sees a summary, through your Passport.', bn: 'কে দেখবে: এই শাখার ঋণ কর্মকর্তা। অন্য ঋণদাতা সারাংশ দেখবেন কিনা তা আপনি পাসপোর্টে ঠিক করবেন।' },
  { en: 'How to revoke: tell the officer or use the Passport screen at any time.', bn: 'কীভাবে প্রত্যাহার করবেন: যেকোনো সময় কর্মকর্তাকে জানান বা পাসপোর্ট পাতা ব্যবহার করুন।' },
];

function Intake() {
  const [consent, setConsent] = React.useState(false);
  const [by, setBy] = React.useState<'borrower' | 'officer'>('borrower');
  // statements
  const [fileName, setFileName] = React.useState('');
  const [password, setPassword] = React.useState('');
  const [cancelled, setCancelled] = React.useState(false);
  const [parsed, setParsed] = React.useState(false);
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
  const [declConfirmed, setDeclConfirmed] = React.useState(false);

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
    { label: 'Consent', done: consent },
    { label: 'Statements', done: parsed },
    { label: 'Ledger photos', done: added > 0 },
    { label: 'Declarations', done: declConfirmed },
  ];
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>{'Consent & intake'}</T></h1>
          <p className="cl-pagehead__sub">Nothing is uploaded in this mockup. Files are not read.</p>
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
          {consent && <Banner tone="positive" title="Consent recorded">4 Dec 2026 · given by {by === 'borrower' ? 'the borrower' : 'the officer on the borrower’s behalf'}</Banner>}
        </div>
      </Card>

      {!consent && <Banner tone="info" title="Record consent to continue">Statements, ledger photos and declarations stay locked until consent is recorded.</Banner>}

      <fieldset className="app-fieldset" disabled={!consent}>
        <Card title="2 · Mobile-money statement" subtitle="bKash PDF or CSV. The password is sent once with the upload and never stored.">
          <div className="app-form">
            <label className="app-drop">
              <Upload size={22} strokeWidth={1.75} />
              <span>{fileName || 'Choose a bKash statement (PDF or CSV)'}</span>
              <input type="file" accept=".pdf,.csv" onChange={(e) => setFileName(e.target.files?.[0]?.name ?? '')} />
            </label>
            <TextField type="password" label="Statement password" hint="Sent once with the upload, never stored" autoComplete="off" value={password} onChange={(e) => setPassword(e.target.value)} />
            <div>
              <CancelButton idle={{ icon: FileText, label: 'Read statement' }} running={{ label: 'Reading statement' }} durationMs={2400} cancelLabel="Cancel reading"
                onStart={() => { setPassword(''); setCancelled(false); }} onComplete={() => setParsed(true)} onCancel={() => setCancelled(true)} />
            </div>
            {cancelled && <p className="app-note">Cancelled. Nothing was read.</p>}
            {parsed && (
              <>
                <Banner tone="positive" icon={FileCheck2} title="Statement read">{parseSummary.pages} pages · {parseSummary.rows} rows · {formatDate(rina.dataRange.from, { short: true })} – {formatDate(rina.dataRange.to)}</Banner>
                <Banner tone="warning" title="1 warning">{parseSummary.warning}</Banner>
              </>
            )}
          </div>
        </Card>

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
          <GroupedList variant="plain" sections={[{ id: 'd', rows: declarations.map((d) => ({
            id: d.id, title: `${d.title} · ${d.detail}`, subtitle: 'Declared by borrower · 2 Dec 2026', value: <ProvenanceTag kind="declared" source="borrower" />,
          })) }]} />
          <div><Button variant={declConfirmed ? 'gray' : 'filled'} icon={Check} onClick={() => setDeclConfirmed(true)} disabled={declConfirmed}>{declConfirmed ? 'Declarations confirmed' : 'Confirm declarations'}</Button></div>
        </Card>
      </fieldset>
    </>
  );
}

export default function Page() {
  return <RinaGate><Intake /></RinaGate>;
}
