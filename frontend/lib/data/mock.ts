import {
  affordability as affordabilitySteps, borrowers, existingInstalment, forecast as forecastFixture, rina, statementPage, summary,
  transactions, weekly,
} from '@/components/creditlens/fixtures';
import { parseSummary } from '@/lib/mock';
import { ApiError } from './errors';
import type { DataSource } from './source';
import type {
  Affordability, ConsentRecord, Declaration, DeclarationInput, DocumentSummary, EvidenceMap, ForecastResponse, PolicySettings,
  SourceRef, StatementRowRef, TracedValue, Transaction,
} from './types';

const INSUFFICIENT = 'Insufficient evidence to estimate repayment capacity.';
const RINA = 'rina';

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function requireBorrower(id: string) {
  if (!borrowers.some((x) => x.id === id)) throw new ApiError(404, 'BORROWER_NOT_FOUND', 'Borrower not found.');
}

// ---- policy: starts at the backend defaults (backend/app/routers/policy.py) ----
let policy: PolicySettings = {
  version: 'default-1', createdAt: null, bufferPct: 0.125, capPct: 0.15, capAbs: null,
  minInstalment: 100, maxInstalment: 5000, maxWeeklyShift: 500, tenorMinWeeks: 12, tenorMaxWeeks: 52,
};
let policyCount = 0;

// ---- declarations ----
const DECLARED_AT = '2026-12-02T10:00:00+06:00';
const decl = (n: number, rest: Omit<DeclarationInput, 'declaredBy'>): Declaration =>
  ({ id: `d${n}`, borrowerId: RINA, declaredBy: 'borrower', declaredAt: DECLARED_AT, ...rest });
const declarations: Record<string, Declaration[]> = {
  [RINA]: [
    decl(1, { kind: 'household_expense', amount: 5250, frequency: 'weekly' }),
    decl(2, { kind: 'business_expense', amount: 4000, frequency: 'weekly' }),
    decl(3, { kind: 'obligation', amount: 1500, frequency: 'weekly', lender: 'NGO loan', remainingInstalments: 18 }),
    decl(4, { kind: 'other_income', amount: 2000, frequency: 'weekly', earner: 'spouse', source: 'wage' }),
  ],
};
let declSeq = 4;

// ---- consents ----
const consented = new Set<string>(); // `${borrowerId}:${scope}`

// ---- affordability refs, mirroring backend/app/engine/affordability.py ----
const declRef = (n: number): SourceRef => ({ kind: 'declaration', declarationId: `d${n}`, declaredBy: 'borrower', declaredAt: DECLARED_AT });
const modelRef = (modelId: string, version: string, assumptions: string[], inputs: SourceRef[] = [], quantile?: 'p25'): SourceRef =>
  ({ kind: 'model', modelId, version, ...(quantile ? { quantile } : {}), inputs, assumptions });
const DOC = 'mock-statement';
const rowRef = (row: number): StatementRowRef => ({ kind: 'statement_row', documentId: DOC, page: 1, rowIndex: row, bbox: statementPage.rows[row].bbox });
const instalmentRow = rowRef(3);

function rinaAffordability(): Affordability {
  const refsByKey: Record<string, SourceRef[]> = {
    income: [modelRef('residual_quantile', '0.1', ['Average P25 of weekly business income, weeks 1–4'], [], 'p25')],
    other_income: [declRef(4)],
    business: [declRef(2)],
    household: [declRef(1)],
    instalments: [declRef(3), instalmentRow],
    buffer: [modelRef('policy', policy.version, ['Lender policy: 12.5% of income'])],
    cap: [modelRef('policy', policy.version, ['15% of conservative income'])],
  };
  // remaining and recommended share one model ref whose inputs are every step up to the buffer
  const inputs = ['income', 'other_income', 'business', 'household', 'instalments', 'buffer'].flatMap((k) => refsByKey[k]);
  const resultRefs = [modelRef('affordability', '1', ['Lender policy: 12.5% of income', '15% of conservative income'], inputs)];
  const steps = affordabilitySteps.map((s) => {
    const provenance = s.key === 'buffer' || s.key === 'cap' ? 'inferred' : s.provenance; // backend marks policy-derived steps inferred
    const refs = refsByKey[s.key] ?? resultRefs;
    return {
      key: s.key, label: s.label, kind: s.kind,
      value: { value: s.value, unit: 'BDT' as const, provenance, refs },
      ...(s.note ? { note: s.note } : {}),
    };
  });
  return {
    status: 'ok',
    policyVersion: policy.version,
    steps,
    recommendedMaxInstalment: steps[steps.length - 1].value,
    instalmentLines: [{ lender: 'NGO loan', weeklyAmount: 1500, provenance: 'observed', excluded: false }],
  };
}

// ---- transactions and evidence map: the fixtures in the backend's shape ----
const CAT_KEY: Record<string, string> = {
  'Business income': 'business_income', 'Transfer in': 'transfer_in', 'Business expense': 'business_expense',
  'Loan repayment': 'loan_repayment', Household: 'household_expense',
};
let txs: Transaction[] = transactions.map((t) => ({
  id: t.id, date: t.date, description: t.description, amount: t.amount, direction: t.direction,
  category: CAT_KEY[t.category] ?? 'other', categoryConfidence: t.confidence, categoryReason: t.reason,
  provenance: t.provenance, source: rowRef(t.row), flags: t.flags,
  corrections: t.correction ? [{ from: CAT_KEY[t.correction.from], to: CAT_KEY[t.correction.to], by: t.correction.by, at: t.correction.at }] : [],
}));

const traced = (value: number, unit: TracedValue['unit'], provenance: TracedValue['provenance'], rows: Transaction[]): TracedValue =>
  ({ value, unit, provenance, refs: rows.map((t) => t.source) });
const inRows = txs.filter((t) => t.direction === 'in');
const outRows = txs.filter((t) => t.direction === 'out');
const incomeRows = inRows.filter((t) => t.category === 'business_income');
const flow = (inflow: number, outflow: number) => ({
  inflow: traced(inflow, 'BDT', 'observed', inRows), outflow: traced(outflow, 'BDT', 'observed', outRows), net: traced(inflow - outflow, 'BDT', 'observed', txs),
});
const rinaMap: EvidenceMap = {
  dateFrom: rina.dataRange.from, dateTo: rina.dataRange.to, weeksOfRecords: rina.weeksOfRecords, leanThreshold: 11000,
  coverage: { observed: 0.67, declared: 0.33 },
  weekly: weekly.map((w) => ({ weekStart: w.weekStart, ...flow(w.inflow, w.outflow), lean: w.lean })),
  monthly: [['2026-08-01', 42900, 30600], ['2026-09-01', 47600, 37100], ['2026-10-01', 53100, 39700], ['2026-11-01', 69350, 50500]]
    .map(([monthStart, i, o]) => ({ monthStart: monthStart as string, ...flow(i as number, o as number) })),
  summary: {
    avgWeeklyIncome: traced(summary.avgWeeklyIncome, 'BDT', 'observed', incomeRows),
    volatility: traced(summary.volatility, 'percent', 'inferred', incomeRows),
    leanWeeks: traced(summary.leanWeeks, 'weeks', 'inferred', incomeRows),
    obligations: traced(existingInstalment, 'BDT', 'observed', txs.filter((t) => t.category === 'loan_repayment')),
  },
};
const emptyMap: EvidenceMap = {
  dateFrom: null, dateTo: null, weeksOfRecords: 0, leanThreshold: null, coverage: null, weekly: [], monthly: [],
  summary: { avgWeeklyIncome: null, volatility: null, leanWeeks: null, obligations: null },
};

const zone = (h: number) => (h <= 4 ? 'actionable' : h <= 12 ? 'higher_uncertainty' : 'illustrative');

export const mockSource: DataSource = {
  async listBorrowers() {
    return borrowers;
  },
  async getBorrower(id) {
    const b = borrowers.find((x) => x.id === id);
    if (!b) throw new ApiError(404, 'BORROWER_NOT_FOUND', 'Borrower not found.');
    return b;
  },
  async getForecast(id): Promise<ForecastResponse> {
    requireBorrower(id);
    if (id !== RINA) {
      throw new ApiError(422, 'INSUFFICIENT_EVIDENCE', INSUFFICIENT, { missing: ['Fewer than 8 weeks of records'] });
    }
    return {
      historyWeeks: weekly.length,
      model: { id: 'residual_quantile', version: '0.1' },
      history: weekly.map((w) => ({ weekStart: w.weekStart, value: w.inflow, provenance: 'observed' as const })),
      points: forecastFixture.map((p) => ({ ...p, baselineSeasonal: null, zone: zone(p.horizon), band: 'empirical' as const, provenance: 'forecast' as const })),
    };
  },
  async getAffordability(id): Promise<Affordability> {
    requireBorrower(id);
    if (id === RINA) return rinaAffordability();
    return {
      status: 'insufficient_evidence', message: INSUFFICIENT, policyVersion: policy.version,
      missing: ['Fewer than 8 weeks of records', 'No household expense declaration', 'No business expense record or declaration', 'No forecast for the next 4 weeks'],
    };
  },
  async getPolicy() {
    return policy;
  },
  async putPolicy(input) {
    if (input.minInstalment > input.maxInstalment) {
      throw new ApiError(422, 'VALIDATION_ERROR', 'minInstalment cannot be larger than maxInstalment.', {});
    }
    if (input.tenorMinWeeks > input.tenorMaxWeeks) {
      throw new ApiError(422, 'VALIDATION_ERROR', 'tenorMinWeeks cannot be larger than tenorMaxWeeks.', {});
    }
    policy = { ...input, version: `v${++policyCount}`, createdAt: new Date().toISOString() };
    return policy;
  },
  async listDeclarations(id) {
    requireBorrower(id);
    return declarations[id] ?? [];
  },
  async createDeclaration(id, input) {
    requireBorrower(id);
    const d: Declaration = { ...input, id: `d${++declSeq}`, borrowerId: id, declaredAt: new Date().toISOString() };
    declarations[id] = [...(declarations[id] ?? []), d];
    return d;
  },
  async giveConsent(id, scope, givenBy): Promise<ConsentRecord> {
    requireBorrower(id);
    consented.add(`${id}:${scope}`);
    return { id: `c${consented.size}-${Date.now()}`, scope, givenBy, givenAt: new Date().toISOString() };
  },
  // no password parameter: the mock never sees it
  async uploadStatement(id, file): Promise<DocumentSummary> {
    requireBorrower(id);
    await wait(400);
    if (!consented.has(`${id}:statements`)) {
      throw new ApiError(403, 'CONSENT_REQUIRED', "Record the borrower's consent before uploading statements.");
    }
    if (!file.name.toLowerCase().endsWith('.pdf')) throw new ApiError(415, 'UNSUPPORTED_FILE', 'Upload a bKash statement PDF.');
    return {
      documentId: DOC, pageCount: parseSummary.pages, rowCount: parseSummary.rows,
      dateFrom: rina.dataRange.from, dateTo: rina.dataRange.to,
      warnings: [{ code: 'balance_inconsistency', page: 3, rowIndex: 12 }],
    };
  },
  async listTransactions(id) {
    requireBorrower(id);
    return id === RINA ? txs : [];
  },
  async recategorise(txId, category, note) {
    const cur = txs.find((t) => t.id === txId);
    if (!cur) throw new ApiError(404, 'TRANSACTION_NOT_FOUND', 'Transaction not found.', { id: txId });
    if (category !== cur.category) {
      const next: Transaction = { ...cur, category, corrections: [...cur.corrections, { from: cur.category, to: category, by: 'officer', at: new Date().toISOString(), ...(note ? { note } : {}) }] };
      txs = txs.map((t) => (t.id === txId ? next : t));
      return next;
    }
    return cur;
  },
  async getStatementPage(docId, n) {
    if (docId !== DOC || n !== 1) throw new ApiError(404, 'PAGE_NOT_FOUND', 'Statement page not found.', { documentId: docId, page: n });
    return { documentId: DOC, page: 1, imageUrl: '', widthPt: statementPage.widthPt, heightPt: statementPage.heightPt, piiBoxes: statementPage.piiBoxes };
  },
  async getEvidenceMap(id) {
    requireBorrower(id);
    return id === RINA ? rinaMap : emptyMap;
  },
  pageImageUrl: () => undefined, // the viewer draws the synthetic page
};
