// Pre-computed mock data for the static mockup. Nothing here is calculated: components only display it.
import type { EvidenceSource } from '@/components/creditlens/evidence';
import { statementPage } from '@/components/creditlens/fixtures';
import type { PassportField } from '@/lib/data/types';

export const REASONS = [
  { code: 'EVIDENCE_INCOMPLETE', en: 'Evidence incomplete', bn: 'প্রমাণ অসম্পূর্ণ' },
  { code: 'FIELD_VISIT_FINDING', en: 'Field visit finding', bn: 'মাঠ পরিদর্শনের তথ্য' },
  { code: 'POLICY_LIMIT', en: 'Lender policy limit', bn: 'প্রতিষ্ঠানের নীতিমালা' },
  { code: 'BORROWER_REQUEST', en: 'Borrower request', bn: 'ঋণগ্রহীতার অনুরোধ' },
  { code: 'OTHER_OBLIGATIONS', en: 'Other obligations found', bn: 'অন্যান্য দায় পাওয়া গেছে' },
  { code: 'OTHER', en: 'Other (explain)', bn: 'অন্যান্য (ব্যাখ্যা করুন)' },
];

export const policyDefaults = { capPct: '15', bufferPct: '12.5', minInstalment: '500', maxInstalment: '3000', maxShiftPct: '40', tenorMin: '26', tenorMax: '52' };

export const parseSummary = { pages: 4, rows: 62, warning: 'Running balance mismatch on page 3 row 12' };

export const declarations = [
  { id: 'd1', title: 'Household expenses', detail: 'BDT 5,250 / week' },
  { id: 'd2', title: 'Business expenses', detail: 'BDT 4,000 / week' },
  { id: 'd3', title: 'NGO loan', detail: 'BDT 1,500 weekly · 18 weeks left' },
  { id: 'd4', title: 'Other household income', detail: 'BDT 2,000 / week · husband, day labour' },
];

/** A statement row as a drawer source. */
export const rowSrc = (i: number, n: number): EvidenceSource => {
  const r = statementPage.rows[i];
  return { id: 'r' + i, n, kind: 'statement_row', title: r.pii ? `${r.desc} ${r.pii}` : r.desc, meta: `Statement p.1 · row ${i + 1} · ${r.date}`, amount: r.credit ?? -(r.debit ?? 0) };
};

/** Passport fields in display order; ids match the API. Raw files, phone and account numbers are never fields. */
export const PASSPORT_FIELDS: { id: PassportField; bn: string; en: string; on: boolean }[] = [
  { id: 'income', bn: 'আয়ের সারাংশ', en: 'Income summary', on: true },
  { id: 'lean', bn: 'কম আয়ের সপ্তাহ', en: 'Lean weeks', on: true },
  { id: 'obligations', bn: 'চলমান কিস্তি', en: 'Existing instalments', on: true },
  { id: 'history', bn: 'কিস্তি পরিশোধের ইতিহাস', en: 'Repayment history', on: true },
  { id: 'identity', bn: 'পরিচয়ের মূল তথ্য', en: 'Identity basics (name, area)', on: false },
];
