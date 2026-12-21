'use client';
// Ask CreditLens: Gemini reads the borrower's whole profile and writes every reply itself; the backend checks each sentence against the engine's facts. Nothing is cached.
import * as React from 'react';
import { ArrowRight, Sparkles } from 'lucide-react';
import { cx, maskText, usePrivacy, useLang } from './util';
import { Button } from './core';
import { Banner } from './feedback';
import { useAsk, useBorrower } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';
import type { AskAnswer, LoanTerms } from '@/lib/data/types';

const MAX = 300;
const REASONS: Record<NonNullable<AskAnswer['reason']>, [string, string]> = {
  UNCITED_SENTENCE: ["A sentence with a figure didn't cite any fact.", 'সংখ্যাসহ একটি বাক্য কোনো তথ্যসূত্র দেয়নি।'],
  UNKNOWN_FACT: ["A sentence cited a fact that doesn't exist.", 'একটি বাক্য এমন তথ্যের উল্লেখ করেছে যা নেই।'],
  UNKNOWN_NUMBER: ["A number in the answer isn't in the engine's facts.", 'উত্তরের একটি সংখ্যা ইঞ্জিনের তথ্যে নেই।'],
  NUMBER_WORD: ['The answer wrote a number in words instead of digits.', 'উত্তরে সংখ্যা অঙ্কে না লিখে কথায় লেখা হয়েছে।'],
  BANNED_PHRASE: ["The answer used wording CreditLens doesn't allow.", 'উত্তরে এমন শব্দ ব্যবহার হয়েছে যা CreditLens অনুমোদন করে না।'],
  WRONG_LANGUAGE: ['The answer mixed in another language.', 'উত্তরে অন্য ভাষার শব্দ মিশে গেছে।'],
  NO_ANSWER: ['Gemini returned no answer.', 'Gemini কোনো উত্তর দেয়নি।'],
};

function Answer({ a, question, names }: { a: AskAnswer; question: string; names: string[] }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const { enabled } = usePrivacy();
  const [open, setOpen] = React.useState<number | null>(null);
  const n = (x: number, digits = 0) => x.toLocaleString(lang === 'bn' ? 'bn-BD' : 'en-GB', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  const used = new Set(a.status === 'verified' ? a.sentences.flatMap((s) => s.factIds) : []);
  const shown = a.facts.filter((f) => used.has(f.id));
  const others = a.facts.filter((f) => !used.has(f.id));
  const num = new Map([...shown, ...others].map((f, i) => [f.id, i + 1]));
  const seen = new Set(a.toolCalls.flatMap((c) => c.factIds));
  const read = a.facts.filter((f) => !seen.has(f.id)).length;
  const cited = new Set(open === null ? [] : a.sentences[open]?.factIds);
  const reason = a.reason ? REASONS[a.reason] : undefined;
  const fact = (f: AskAnswer['facts'][number]) => (
    <li key={f.id} className={cx(cited.has(f.id) && 'is-cited')}>
      {cited.has(f.id) && <ArrowRight size={14} strokeWidth={2.4} aria-label={t('Cited by the selected sentence', 'নির্বাচিত বাক্য এটি উল্লেখ করেছে')} />}
      {t(f.text.en, f.text.bn)}
    </li>
  );
  const last =
    a.status === 'verified' ? t(`Checker: ${n(a.checks.verified)} of ${n(a.checks.sentences)} sentences verified`, `যাচাই: ${n(a.checks.sentences)}টির মধ্যে ${n(a.checks.verified)}টি বাক্য যাচাইকৃত`)
    : a.status === 'unverified' ? `${t('Checker rejected the answer', 'যাচাই উত্তর বাতিল করেছে')}${reason ? `: ${t(...reason)}` : ''}`
    : t("Outside this borrower's assessment", 'এই ঋণগ্রহীতার মূল্যায়নের বাইরে');
  return (
    <div className="cl-ask__answer">
      <p className="cl-ask__question">{enabled ? maskText(question, names) : question}</p>
      <div className="cl-ask__proof">
        <span className="cl-ask__label"><Sparkles size={13} strokeWidth={2} />{t('AI-written', 'এআই-লিখিত')}</span>
        <span className="cl-muted">
          {t(`Live call · ${a.model} · ${n(a.latencyMs / 1000, 1)} s${a.tokens === null ? '' : ` · ${n(a.tokens)} tokens`}`,
            `সরাসরি কল · ${a.model} · ${n(a.latencyMs / 1000, 1)} সেকেন্ড${a.tokens === null ? '' : ` · ${n(a.tokens)} টোকেন`}`)}
        </span>
      </div>
      <ol className="cl-ask__steps" aria-label={t('What happened', 'কী ঘটেছে')}>
        <li>{t(`Gemini read the question and ${n(read)} profile facts`, `Gemini প্রশ্ন এবং ${n(read)}টি প্রোফাইল তথ্য পড়েছে`)}</li>
        {a.toolCalls.map((c, i) => <li key={i}>{t(c.label.en, c.label.bn)}</li>)}
        <li className={cx(a.status === 'verified' && 'is-ok')}>{last}</li>
      </ol>
      {a.status === 'unverified' && (
        <Banner tone="warning" title={t("Couldn't verify an answer", 'উত্তর যাচাই করা যায়নি')}>{reason && t(...reason)}</Banner>
      )}
      {a.status === 'declined' && (
        <Banner tone="info" title={t('Outside this assessment', 'এই মূল্যায়নের বাইরে')}>{a.sentences.map((s, i) => <p key={i} className="cl-ask__fixed" lang={a.lang}>{s.text}</p>)}</Banner>
      )}
      {a.status === 'verified' && (
        <p className="cl-ask__sentences" lang={a.lang}>
          {a.sentences.map((s, i) => (
            <span key={i} className="cl-ask__sentence">
              {s.factIds.length === 0 ? s.text : (
                // markers inside the button: a button lays out as an inline block, so markers after it wrap to the next line
                <button type="button" className="cl-ask__say" aria-pressed={open === i} onClick={() => setOpen(open === i ? null : i)}>
                  {s.text}{s.factIds.map((id) => num.has(id) && <sup key={id} className="cl-ask__mark">[{num.get(id)}]</sup>)}
                </button>
              )}
            </span>
          ))}
        </p>
      )}
      {shown.length > 0 && (
        <div>
          <h3 className="cl-section-label">{t('Based on these facts', 'যে তথ্যের ভিত্তিতে')}</h3>
          <ol className="cl-ask__facts">{shown.map(fact)}</ol>
        </div>
      )}
      {others.length > 0 && (
        <details className="cl-ask__more">
          <summary>{t(`Other profile facts Gemini was given (${n(others.length)})`, `Gemini-কে দেওয়া অন্য প্রোফাইল তথ্য (${n(others.length)})`)}</summary>
          <ol className="cl-ask__facts" start={shown.length + 1}>{others.map(fact)}</ol>
        </details>
      )}
    </div>
  );
}

export function AskPanel({ borrowerId, loan }: { borrowerId: string; loan: LoanTerms }) {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const m = useAsk(borrowerId);
  const borrower = useBorrower(borrowerId);
  const [text, setText] = React.useState('');
  const hintId = React.useId();
  const ask = (question: string) => {
    const q = question.trim();
    if (q && !m.isPending) m.mutate({ question: q, lang, loan });
  };
  const err = m.error;
  return (
    <div className="cl-ask">
      <form className="cl-ask__form" onSubmit={(e) => { e.preventDefault(); ask(text); }}>
        <div className="cl-field">
          <label htmlFor={`${hintId}-q`} className="cl-field__label">{t('Your question', 'আপনার প্রশ্ন')}</label>
          <div className="cl-field__box cl-ask__box">
            <textarea id={`${hintId}-q`} rows={2} maxLength={MAX} value={text} disabled={m.isPending} aria-describedby={hintId}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); ask(text); } }} />
          </div>
          <div id={hintId} className="cl-field__hint cl-ask__hint">
            <span>{t("Ask anything about this borrower's profile or loan. Don't type names or phone numbers.", 'এই ঋণগ্রহীতার প্রোফাইল বা ঋণ নিয়ে যেকোনো প্রশ্ন করুন। নাম বা ফোন নম্বর লিখবেন না।')}</span>
            <span className="cl-nowrap">{text.length}/{MAX}</span>
          </div>
        </div>
        <div><Button type="submit" variant="filled" size="lg" disabled={m.isPending || !text.trim()}>{t('Ask', 'জিজ্ঞাসা করুন')}</Button></div>
      </form>
      {m.isPending && <p className="cl-ask__pending" role="status" aria-live="polite">{t("Gemini is reading the borrower's profile…", 'Gemini ঋণগ্রহীতার প্রোফাইল পড়ছে…')}</p>}
      {err && (
        err instanceof ApiError && err.code === 'AI_UNAVAILABLE' ? <Banner tone="warning" title={t('AI is not available right now', 'এআই এখন পাওয়া যাচ্ছে না')}>{err.message}</Banner>
        : err instanceof ApiError && err.code === 'VALIDATION_ERROR' ? <Banner tone="warning" title={t('Check the question', 'প্রশ্নটি যাচাই করুন')}>{err.message}</Banner>
        : (
          <Banner tone="critical" title={t("Couldn't get an answer", 'উত্তর পাওয়া যায়নি')}
            action={<Button onClick={() => m.mutate(m.variables!)}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>
            {t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}
          </Banner>
        )
      )}
      {m.data && <Answer key={m.submittedAt} a={m.data} question={m.variables!.question} names={borrower.data ? [borrower.data.name] : []} />}
    </div>
  );
}
