'use client';
import * as React from 'react';
import { Check, EyeOff, ScanText, X } from 'lucide-react';
import { Button, ProvenanceTag, TextField } from '@/components/creditlens/core';
import { Banner } from '@/components/creditlens/feedback';
import { cx, formatBDT, usePrivacy, useLang } from '@/components/creditlens/util';
import { SelectField } from '@/components/app/SelectField';
import { useAddLedgerEntry, useReadLedgerAmount } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { LedgerBox, LedgerEntry, LedgerPhoto } from '@/lib/data/types';

type Pair = readonly [en: string, bn: string];
const TYPES: Record<LedgerEntry['type'], Pair> = { income: ['Income', 'আয়'], expense: ['Expense', 'খরচ'], credit_given: ['Credit given', 'বাকি দেওয়া'], repayment_received: ['Repayment received', 'বাকি আদায়'] };
const MIN_BOX = 0.02; // the backend refuses smaller boxes
const UNSURE = 0.8; // a digit read with less confidence than this is highlighted for the officer to check
// team's handwritten test pages (27 amounts), whole-amount reader: at or above this 20 of 21 were right, below it 3 of 6
const LOW = 0.75;
const BN = '০১২৩৪৫৬৭৮৯';
const toBn = (s: string) => s.replace(/\d/g, (d) => BN[+d]);
const toLatin = (s: string) => s.replace(/[০-৯]/g, (d) => String(BN.indexOf(d)));
const today = () => new Date().toISOString().slice(0, 10);

/** Draw a box around one handwritten amount; our model reads it; the officer confirms or edits before anything is saved. */
export function LedgerReader({ borrowerId, photo, entries }: { borrowerId: string; photo: LedgerPhoto; entries: LedgerEntry[] }) {
  const lang = useLang();
  const t = (p: Pair) => (lang === 'bn' ? p[1] : p[0]);
  const { enabled: privacy } = usePrivacy();
  const read = useReadLedgerAmount();
  const add = useAddLedgerEntry(borrowerId);
  const stage = React.useRef<HTMLDivElement>(null);
  const [drag, setDrag] = React.useState<{ x: number; y: number }>();
  const [box, setBox] = React.useState<LedgerBox>();
  const [amount, setAmount] = React.useState('');
  const [date, setDate] = React.useState(today);
  const [type, setType] = React.useState<LedgerEntry['type']>('income');
  const [note, setNote] = React.useState('');
  const [saved, setSaved] = React.useState<LedgerEntry>();

  const at = (e: React.PointerEvent) => {
    const r = stage.current!.getBoundingClientRect();
    return { x: Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), y: Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)) };
  };
  const start = (e: React.PointerEvent) => {
    if (privacy) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const p = at(e);
    setDrag(p); setBox([p.x, p.y, p.x, p.y]); setSaved(undefined); read.reset(); add.reset();
  };
  const move = (e: React.PointerEvent) => {
    if (!drag) return;
    const p = at(e);
    setBox([Math.min(drag.x, p.x), Math.min(drag.y, p.y), Math.max(drag.x, p.x), Math.max(drag.y, p.y)]);
  };
  const end = () => {
    setDrag(undefined);
    if (box && (box[2] - box[0] < MIN_BOX || box[3] - box[1] < MIN_BOX)) setBox(undefined);
  };
  const clear = () => { setBox(undefined); setAmount(''); read.reset(); };

  const readBox = () => box && read.mutate({ photoId: photo.id, box: box.map((v) => Math.round(v * 1000) / 1000) as LedgerBox }, {
    onSuccess: (r) => setAmount(r.value === null ? '' : String(r.value)),
  });
  const amountOk = /^\d+(\.\d{1,2})?$/.test(amount) && Number(amount) > 0;
  const save = (e: React.FormEvent) => {
    e.preventDefault();
    if (!box || !amountOk || add.isPending) return;
    // what the model read is kept with the entry even when the officer changed it, so the correction stays visible
    const reading = read.data && read.data.text ? { text: read.data.text, confidence: read.data.confidence, model: read.data.model.name } : undefined;
    add.mutate({ photoId: photo.id, input: { date, amount: Number(amount), type, note: note.trim() || undefined, box, reading } }, {
      onSuccess: (entry) => { setSaved(entry); setBox(undefined); setAmount(''); setNote(''); read.reset(); },
    });
  };
  const readError = read.error instanceof ApiError && read.error.code === 'MODEL_UNAVAILABLE'
    ? t(['The amount reader is not available here. Type the amount from the photo instead.', 'এখানে অঙ্ক-পড়ার মডেল নেই। ছবি দেখে পরিমাণ লিখে দিন।'])
    : read.error ? t(["Couldn't read this box. Draw it again around one amount, or type the amount.", 'এই ঘরটি পড়া যায়নি। একটি পরিমাণের চারপাশে আবার ঘর আঁকুন, অথবা পরিমাণ লিখে দিন।']) : undefined;
  const r = read.data;

  return (
    <div className="cl-reader">
      <div className="cl-reader__stage">
        <div ref={stage} className={cx('cl-reader__photo', privacy && 'is-hidden')} onPointerDown={start} onPointerMove={move} onPointerUp={end} onPointerCancel={end}>
          {/* eslint-disable-next-line @next/next/no-img-element -- an API image behind consent checks, not a static asset */}
          <img src={photo.url} alt={t(['Uploaded ledger page', 'আপলোড করা খাতার পাতা'])} draggable={false} />
          {entries.map((e) => (
            <span key={e.id} className="cl-marker" style={{ left: `${e.marker.x * 100}%`, top: `${e.marker.y * 100}%` }} aria-hidden>{e.n}</span>
          ))}
          {box && !privacy && (
            <span className="cl-reader__box" style={{ left: `${box[0] * 100}%`, top: `${box[1] * 100}%`, width: `${(box[2] - box[0]) * 100}%`, height: `${(box[3] - box[1]) * 100}%` }}>
              {r?.digits.map((d, i) => d.confidence < UNSURE && (
                <span key={i} className="cl-reader__unsure" style={{ left: `${d.box[0] * 100}%`, top: `${d.box[1] * 100}%`, width: `${(d.box[2] - d.box[0]) * 100}%`, height: `${(d.box[3] - d.box[1]) * 100}%` }} />
              ))}
            </span>
          )}
        </div>
        {privacy && (
          <div className="cl-reader__privacy" role="note">
            <EyeOff size={18} strokeWidth={1.9} aria-hidden />
            {t(['Privacy mode hides ledger photos: they can show names and phone numbers. Turn privacy mode off to read amounts.', 'গোপনীয়তা মোডে খাতার ছবি লুকানো থাকে, কারণ এতে নাম ও ফোন নম্বর থাকতে পারে। পরিমাণ পড়তে গোপনীয়তা মোড বন্ধ করুন।'])}
          </div>
        )}
      </div>

      <div className="app-form">
        <p className="app-note">
          {box ? t(['Box drawn. Let the model read it, or type the amount yourself.', 'ঘর আঁকা হয়েছে। মডেল দিয়ে পড়ুন, অথবা নিজে পরিমাণ লিখুন।'])
            : t(['Drag a box around one amount on the photo.', 'ছবিতে একটি পরিমাণের চারপাশে টেনে একটি ঘর আঁকুন।'])}
        </p>
        <div className="app-row">
          <Button variant="filled" icon={ScanText} disabled={!box || privacy || read.isPending} onClick={readBox}>
            {read.isPending ? t(['Reading…', 'পড়া হচ্ছে…']) : t(['Read amount', 'পরিমাণ পড়ুন'])}
          </Button>
          <Button icon={X} disabled={!box} onClick={clear}>{t(['Clear box', 'ঘর মুছুন'])}</Button>
        </div>
        {readError && <Banner tone="info" title={t(['Type the amount', 'পরিমাণ লিখুন'])}>{readError}</Banner>}

        {r && (
          <div className="cl-reader__result" aria-live="polite">
            <div className="cl-reader__label">{t(['AI reading · the officer confirms', 'এআই পাঠ · কর্মকর্তা নিশ্চিত করবেন'])}</div>
            {r.text === '' ? (
              <p className="app-note">{t(['No digits found in this box. Draw it again, or type the amount.', 'এই ঘরে কোনো সংখ্যা পাওয়া যায়নি। আবার আঁকুন, অথবা পরিমাণ লিখুন।'])}</p>
            ) : (
              <>
                <div className="cl-reader__digits">
                  {r.digits.map((d, i) => (
                    <span key={i} className={cx('cl-reader__digit', d.confidence < UNSURE && 'is-unsure')} title={`${Math.round(d.confidence * 100)}%`}>
                      <span className="cl-bn">{BN[d.digit]}</span>
                      <small>{Math.round(d.confidence * 100)}%</small>
                    </span>
                  ))}
                  <span className="cl-reader__arrow" aria-hidden>→</span>
                  <span className="cl-strong">{formatBDT(r.value ?? 0, { lang })}</span>
                </div>
                {r.confidence < LOW && (
                  <Banner tone="warning" title={t(['Low confidence: check this reading', 'নিশ্চয়তা কম: এই পাঠ যাচাই করুন'])}>
                    {t(['The model is unsure about at least one digit. Compare every digit with the photo, or type the amount yourself.', 'মডেল অন্তত একটি সংখ্যা নিয়ে নিশ্চিত নয়। প্রতিটি সংখ্যা ছবির সাথে মিলিয়ে দেখুন, অথবা নিজে পরিমাণ লিখুন।'])}
                  </Banner>
                )}
                <p className="app-note">
                  {lang === 'bn'
                    ? `এই পড়ায় সবচেয়ে কম নিশ্চয়তা: ${toBn(String(Math.round(r.confidence * 100)))}%। ${r.digits.some((d) => d.confidence < UNSURE) ? 'হলুদ চিহ্নিত সংখ্যাগুলো ছবির সাথে মিলিয়ে দেখুন।' : ''}`
                    : `Lowest confidence in this reading: ${Math.round(r.confidence * 100)}%. ${r.digits.some((d) => d.confidence < UNSURE) ? 'Check the digits marked in yellow against the photo.' : ''}`}
                </p>
                <p className="app-note">
                  {r.model.name === 'bangla_amounts'
                    ? lang === 'bn'
                      ? `মডেল: পুরো হাতে লেখা অঙ্ক একবারে পড়ে। নতুন লেখকদের হাতের লেখায় তৈরি কৃত্রিম অঙ্কের ${toBn(String(Math.round(r.model.testAccuracy * 1000) / 10))}% হুবহু সঠিক (BanglaLekha-Isolated থেকে তৈরি, আসল খাতার ছবি নয়)।`
                      : `Model: reads the whole handwritten amount at once. ${Math.round(r.model.testAccuracy * 1000) / 10}% of synthetic amounts read exactly, in handwriting it never saw (built from BanglaLekha-Isolated, not real ledger photos).`
                    : lang === 'bn'
                      ? `মডেল: হাতে লেখা বাংলা সংখ্যা, নতুন লেখকদের উপর পরীক্ষায় ${toBn(String(Math.round(r.model.testAccuracy * 1000) / 10))}% সঠিক (BanglaLekha-Isolated)।`
                      : `Model: handwritten Bangla digits, ${Math.round(r.model.testAccuracy * 1000) / 10}% correct on writers it never saw (BanglaLekha-Isolated test set).`}
                </p>
              </>
            )}
          </div>
        )}

        <form className="app-form" onSubmit={save}>
          <TextField label={t(['Amount', 'পরিমাণ'])} inputMode="decimal" suffix="BDT" placeholder="0" value={amount} disabled={!box}
            onChange={(e) => setAmount(toLatin(e.target.value))} hint={t(['Check it against the photo. Bangla digits are accepted.', 'ছবির সাথে মিলিয়ে দেখুন। বাংলা সংখ্যা চলবে।'])}
            error={amount !== '' && !amountOk ? t(['Enter an amount above 0, up to 2 decimals', '০-র বেশি পরিমাণ দিন, দশমিকের পর সর্বোচ্চ ২ ঘর']) : undefined} />
          <TextField type="date" label={t(['Date on the line', 'লাইনের তারিখ'])} value={date} disabled={!box} onChange={(e) => setDate(e.target.value)} />
          <SelectField label={t(['Kind', 'ধরন'])} value={type} disabled={!box} onChange={(e) => setType(e.target.value as LedgerEntry['type'])}>
            {Object.entries(TYPES).map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
          </SelectField>
          <TextField label={t(['Note as written (optional)', 'লেখা নোট (ঐচ্ছিক)'])} maxLength={200} value={note} disabled={!box} onChange={(e) => setNote(e.target.value)} />
          {add.error && <Banner tone="critical" title={t(["Couldn't save the line", 'লাইনটি সংরক্ষণ করা যায়নি'])}>{add.error instanceof ApiError && add.error.status === 422 ? add.error.message : t(['Something went wrong. Try again.', 'কিছু একটা সমস্যা হয়েছে। আবার চেষ্টা করুন।'])}</Banner>}
          <div className="app-row">
            <Button type="submit" variant="filled" icon={Check} disabled={!box || !amountOk || add.isPending}>
              {add.isPending ? t(['Saving…', 'সংরক্ষণ হচ্ছে…']) : t(['Confirm line', 'লাইন নিশ্চিত করুন'])}
            </Button>
            <ProvenanceTag kind="declared" source={t(['paper ledger', 'কাগজের খাতা'])} lang={lang} />
          </div>
        </form>
        {saved && (
          <Banner tone="positive" title={lang === 'bn' ? `লাইন ${toBn(String(saved.n))} সংরক্ষিত, ঘোষিত হিসেবে` : `Line ${saved.n} saved as declared`}>
            {formatBDT(saved.amount, { lang })}
            {saved.reading && saved.reading.text !== String(saved.amount)
              ? t([` · the model read ${saved.reading.text}; your correction is kept next to it.`, ` · মডেল পড়েছিল ${toBn(saved.reading.text)}; আপনার সংশোধন পাশে রাখা আছে।`])
              : ''}
          </Banner>
        )}
      </div>
    </div>
  );
}
