// Pre-computed mock data for the static mockup. Nothing here is calculated: components only display it.
import type { EvidenceSource } from '@/components/creditlens/evidence';
import { statementPage } from '@/components/creditlens/fixtures';

export const REASONS = [
  { code: 'EVIDENCE_INCOMPLETE', en: 'Evidence incomplete', bn: 'প্রমাণ অসম্পূর্ণ' },
  { code: 'FIELD_VISIT_FINDING', en: 'Field visit finding', bn: 'মাঠ পরিদর্শনের তথ্য' },
  { code: 'POLICY_LIMIT', en: 'Lender policy limit', bn: 'প্রতিষ্ঠানের নীতিমালা' },
  { code: 'BORROWER_REQUEST', en: 'Borrower request', bn: 'ঋণগ্রহীতার অনুরোধ' },
  { code: 'OTHER_OBLIGATIONS', en: 'Other obligations found', bn: 'অন্যান্য দায় পাওয়া গেছে' },
  { code: 'OTHER', en: 'Other (explain)', bn: 'অন্যান্য (ব্যাখ্যা করুন)' },
];

export const policyDefaults = { capPct: '15', bufferPct: '12.5', minInstalment: '500', maxInstalment: '3000', maxShiftPct: '40', tenorMin: '26', tenorMax: '52' };

type ReconLine = { key: string; label: string; value?: number; text?: string };
const base = [
  { key: 'digital', label: 'Digital income records', value: 6350 },
  { key: 'ledger', label: 'Ledger income (photographed pages)', value: 5000 },
];
export const reconSummary: Record<'pending' | 'confirmed' | 'rejected', ReconLine[]> = {
  pending: [...base, { key: 'dup', label: 'Possible duplicate, same payment in both', text: 'Awaiting officer review' }, { key: 'total', label: 'Reconciled income estimate', text: 'Pending' }],
  confirmed: [...base, { key: 'dup', label: 'Confirmed duplicate, same payment in both', value: -1500 }, { key: 'total', label: 'Reconciled income estimate', value: 9850 }],
  rejected: [...base, { key: 'dup', label: 'Duplicate rejected, both entries counted', value: 0 }, { key: 'total', label: 'Reconciled income estimate', value: 11350 }],
};

export const parseSummary = { pages: 4, rows: 62, warning: 'Running balance mismatch on page 3 row 12' };

export const declarations = [
  { id: 'd1', title: 'Household expenses', detail: 'BDT 5,250 / week' },
  { id: 'd2', title: 'Business expenses', detail: 'BDT 4,000 / week' },
  { id: 'd3', title: 'NGO loan', detail: 'BDT 1,500 weekly · 18 weeks left' },
  { id: 'd4', title: 'Other household income', detail: 'BDT 2,000 / week · husband, day labour' },
];

export const modelCard = {
  models: [
    { id: 'baseline', name: 'Recent median / event-aligned seasonal naive', kind: 'Baseline' },
    { id: 'residual_quantile', name: 'Residual quantile (residual_quantile 0.1)', kind: 'Quantile model' },
  ],
  limits: [
    'Short history: about 16 weeks per borrower.',
    'No annual seasonality can be learned from six months of records.',
    'Cash earnings are partly unobserved; declared values carry the borrower’s own estimate.',
    'Synthetic borrowers are not real-world validation.',
  ],
};

/** A statement row as a drawer source. */
export const rowSrc = (i: number, n: number): EvidenceSource => {
  const r = statementPage.rows[i];
  return { id: 'r' + i, n, kind: 'statement_row', title: r.pii ? `${r.desc} ${r.pii}` : r.desc, meta: `Statement p.1 · row ${i + 1} · ${r.date}`, amount: r.credit ?? -(r.debit ?? 0) };
};

export const PASSPORT_FIELDS = [
  { id: 'income', bn: 'আয়ের সারাংশ', en: 'Income summary', on: true },
  { id: 'lean', bn: 'কম আয়ের সপ্তাহ', en: 'Lean weeks', on: true },
  { id: 'oblig', bn: 'চলমান ঋণ', en: 'Existing obligations', on: true },
  { id: 'history', bn: 'কিস্তি পরিশোধের ইতিহাস', en: 'Repayment history', on: true },
  { id: 'identity', bn: 'পরিচয়ের মূল তথ্য', en: 'Identity basics (name, area)', on: false },
];
