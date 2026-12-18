import {
  affordability as affordabilitySteps, borrowers, existingInstalment, forecast as forecastFixture, ledger as ledgerFixture, rina, schedule as scheduleFixture,
  statementPage, summary, transactions, weekly,
} from '@/components/creditlens/fixtures';
import { parseSummary } from '@/lib/mock';
import { ApiError } from './errors';
import type { DataSource } from './source';
import type {
  Affordability, ConsentRecord, Decision, DecisionInput, Declaration, DeclarationInput, DocumentSummary, EvidenceMap, ForecastResponse, Ledger, LoanTerms, ReconAction, ReconCandidate, Reconciliation, PolicySettings,
  ScheduleOption, ScheduleResult, SourceRef, StatementRowRef, TracedValue, Transaction,
} from './types';

const INSUFFICIENT = 'Insufficient evidence to estimate repayment capacity.';
const RINA = 'rina';

const rinaLedger: Ledger = {
  photos: [{ id: ledgerFixture.photo.id, width: ledgerFixture.photo.width, height: ledgerFixture.photo.height, takenAt: ledgerFixture.photo.takenAt, synthetic: true }],
  entries: ledgerFixture.entries.map((e) => ({ ...e, photoId: ledgerFixture.photo.id, provenance: 'declared' as const })),
};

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

// ---- reconciliation: the fixture story, bKash 6,350 + ledger 5,000 − confirmed 1,500 = 9,850 ----
const MOCK_MATCH = 'l2:t2';
let mockMatch: { action: Exclude<ReconAction, 'undo'>; at: string } | undefined;

function rinaReconciliation(): Reconciliation {
  const digital = txs.filter((t) => t.direction === 'in' && t.category === 'business_income');
  const income = rinaLedger.entries.filter((e) => e.type === 'income');
  const ledgerRef = (e: Ledger['entries'][number]): SourceRef => ({ kind: 'ledger_entry', photoId: e.photoId, entryId: e.id, marker: e.marker });
  const t = txs.find((x) => x.id === 't2')!;
  const e = rinaLedger.entries.find((x) => x.id === 'l2')!;
  const status = mockMatch ? (mockMatch.action === 'confirm' ? 'confirmed' : 'rejected') : 'pending';
  const candidate: ReconCandidate = {
    id: MOCK_MATCH, score: 1, daysApart: 0, status, decidedBy: mockMatch ? 'officer' : null, decidedAt: mockMatch?.at ?? null,
    reasons: [
      { en: 'Same amount (BDT 1,500)', bn: 'একই পরিমাণ (BDT ১,৫০০)' }, { en: 'Same date', bn: 'একই তারিখ' },
      { en: 'Same direction (money in)', bn: 'একই দিক (টাকা এসেছে)' }, { en: 'Ledger note mentions bKash', bn: 'খাতার নোটে বিকাশ লেখা আছে' },
    ],
    digital: { id: t.id, date: t.date, amount: t.amount, direction: t.direction, description: t.description, provenance: 'observed', source: t.source },
    ledger: { id: e.id, n: e.n, date: e.date, amount: e.amount, type: e.type, note: e.note, provenance: 'declared', source: ledgerRef(e) },
  };
  const sum = (xs: { amount: number }[]) => xs.reduce((a, x) => a + x.amount, 0);
  const dup = status === 'confirmed' ? e.amount : 0;
  const digitalRefs = digital.map((x) => x.source), ledgerRefs = income.map(ledgerRef);
  return {
    candidates: [candidate],
    summary: {
      dateFrom: rinaLedger.entries[0].date, dateTo: rinaLedger.entries.at(-1)!.date,
      digitalIncome: { value: sum(digital), unit: 'BDT', provenance: 'observed', refs: digitalRefs },
      ledgerIncome: { value: sum(income), unit: 'BDT', provenance: 'declared', refs: ledgerRefs },
      confirmedDuplicates: { value: dup, unit: 'BDT', provenance: 'inferred', refs: dup ? [t.source, ledgerRef(e)] : [] },
      reconciledIncome: { value: sum(digital) + sum(income) - dup, unit: 'BDT', provenance: 'inferred', refs: [...digitalRefs, ...ledgerRefs] },
    },
  };
}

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

const NO_SCHEDULE = 'No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor.';
const addWeeks = (iso: string, n: number) => new Date(Date.parse(iso) + n * 7 * 864e5).toISOString().slice(0, 10);

/**
 * ponytail: a short copy of backend/app/engine/schedule.py so the offline demo reacts to the loan terms; the backend is
 * the source of truth. Capacity comes from the fixture (repeated past 16 weeks). Whole paisa inside, taka out.
 */
function rinaSchedule({ principal, serviceCharge, tenorWeeks: n }: LoanTerms): ScheduleResult {
  const p = (taka: number) => Math.round(taka * 100);
  const fx = scheduleFixture.weeks;
  const cap = Array.from({ length: n }, (_, i) => p(fx[i % fx.length].capacityP25));
  const total = p(principal) + p(serviceCharge);
  const now = new Date();
  const start = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate() + 7 - ((now.getDay() + 6) % 7))).toISOString().slice(0, 10); // Monday after today
  const base = Math.floor(total / n), rem = total % n;
  const rigid = Array.from({ length: n }, (_, i) => base + (i >= n - rem ? 1 : 0));
  const [min, max, shift] = [p(policy.minInstalment), p(policy.maxInstalment), p(policy.maxWeeklyShift)];
  const lb = rigid.map((r) => Math.max(min, r - shift));
  const ub = rigid.map((r) => Math.min(max, r + shift));
  const option = (kind: 'rigid' | 'fitted', x: number[]): ScheduleOption => {
    const weeks = x.map((v, i) => ({ weekStart: addWeeks(start, i), instalment: v / 100, capacityP25: cap[i] / 100, pressure: v > cap[i] || cap[i] <= 0 }));
    return { kind, weeks, pressureWeeks: weeks.filter((w) => w.pressure).length,
      totals: { principal, serviceCharge, totalRepayment: total / 100, maturity: weeks[n - 1].weekStart } };
  };
  const bdt = (v: number) => `BDT ${v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const constraints = [`Each weekly instalment moves at most ${bdt(policy.maxWeeklyShift)} from the equal schedule`,
    `Each instalment is at least ${bdt(policy.minInstalment)}`, `Each instalment is at most ${bdt(policy.maxInstalment)}`,
    'Maturity unchanged', 'Total repayment unchanged'];
  const out = { rigid: option('rigid', rigid), constraints, policyVersion: policy.version };
  if (rigid.some((r, i) => lb[i] > r || ub[i] < r)) return { ...out, feasible: false, message: NO_SCHEDULE };
  const x = [...rigid];
  let freed = 0;
  x.forEach((v, i) => { if (v > cap[i]) { const to = Math.max(lb[i], cap[i]); freed += v - to; x[i] = to; } });
  const give = (room: (i: number) => number) => {
    for (const i of x.map((_, i) => i).sort((a, b) => room(b) - room(a) || a - b)) {
      const add = Math.min(freed, Math.max(room(i), 0));
      x[i] += add; freed -= add;
    }
  };
  give((i) => Math.min(ub[i], cap[i]) - x[i]);
  give((i) => (x[i] > cap[i] ? ub[i] - x[i] : 0));
  give((i) => (x[i] <= cap[i] ? ub[i] - x[i] : 0));
  const fitted = option('fitted', x);
  const feasible = fitted.pressureWeeks === 0;
  return { ...out, fitted, feasible, ...(feasible ? {} : { message: NO_SCHEDULE }) };
}

// ---- decisions: append-only, newest last; synthetic history so the override log isn't empty offline ----
const REASON_CODES = ['EVIDENCE_INCOMPLETE', 'FIELD_VISIT_FINDING', 'POLICY_LIMIT', 'BORROWER_REQUEST', 'OTHER_OBLIGATIONS', 'OTHER'];
const past = (id: string, at: string, borrowerId: string, principal: number, instalment: number, outcome: Decision['outcome'],
  reason?: [string, string], final?: Decision['final']): Decision => ({
  id, at: `${at}T11:00:00+06:00`, borrowerId, officer: 'Tania A.', loan: { principal, serviceCharge: principal * 0.12, tenorWeeks: 16 },
  recommendation: { amount: principal, instalment, schedule: 'fitted' }, outcome, isOverride: outcome !== 'approve', policyVersion: 'default-1',
  ...(final ? { final } : {}), ...(reason ? { reasonCode: reason[0], reasonText: reason[1] } : {}),
});
const decisions: Decision[] = [
  past('s1', '2026-11-24', 'moriom', 18000, 1200, 'modify', ['BORROWER_REQUEST', 'Borrower asked for a shorter tenor with a smaller loan.'], { amount: 12000, instalment: 900, schedule: 'fitted' }),
  past('s2', '2026-11-26', 'shahana', 25000, 1800, 'approve'),
  past('s3', '2026-11-28', 'nasima', 15000, 1000, 'decline', ['EVIDENCE_INCOMPLETE', 'No upload for three weeks and no household declaration yet.']),
  past('s4', '2026-12-01', 'jahanara', 28000, 2000, 'modify', ['OTHER_OBLIGATIONS', 'Field visit found a second informal loan repaid weekly.'], { amount: 20000, instalment: 1500, schedule: 'fitted' }),
  past('s5', '2026-12-03', 'kulsum', 20000, 1400, 'modify', ['FIELD_VISIT_FINDING', 'Stall closes two weeks for the festival season.'], { amount: 20000, instalment: 1250, schedule: 'fitted' }),
];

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
  async getSchedule(id, terms): Promise<ScheduleResult> {
    requireBorrower(id);
    if (!(terms.principal > 0) || !(terms.serviceCharge >= 0)) {
      throw new ApiError(422, 'VALIDATION_ERROR', 'Principal must be above 0 and service charge at least 0.', {});
    }
    if (!Number.isInteger(terms.tenorWeeks) || terms.tenorWeeks < policy.tenorMinWeeks || terms.tenorWeeks > policy.tenorMaxWeeks) {
      throw new ApiError(422, 'VALIDATION_ERROR', `Tenor must be ${policy.tenorMinWeeks}–${policy.tenorMaxWeeks} weeks under lender policy.`, {});
    }
    if (id !== RINA) {
      throw new ApiError(422, 'INSUFFICIENT_EVIDENCE', INSUFFICIENT, { missing: ['Fewer than 8 weeks of records'] });
    }
    return rinaSchedule(terms);
  },
  async createDecision(id, input): Promise<Decision> {
    requireBorrower(id);
    const text = input.reasonText?.trim();
    if (input.outcome !== 'approve' && (!input.reasonCode || !REASON_CODES.includes(input.reasonCode) || !text || text.length < 10 || text.length > 500)) {
      throw new ApiError(422, 'VALIDATION_ERROR', 'Modify and Decline need a reason code and a reason of at least 10 characters.', {});
    }
    if ((input.outcome === 'modify') !== !!input.final) throw new ApiError(422, 'VALIDATION_ERROR', 'Final terms are given with Modify only.', {});
    const schedule = await this.getSchedule(id, input.loan).catch((e) => {
      if (e instanceof ApiError && e.code === 'INSUFFICIENT_EVIDENCE') return undefined;
      throw e;
    });
    if (!schedule && input.outcome === 'approve') {
      throw new ApiError(422, 'INSUFFICIENT_EVIDENCE', INSUFFICIENT, { missing: ['Fewer than 8 weeks of records'] });
    }
    const moved = schedule?.fitted?.weeks.some((w, i) => w.instalment !== schedule.rigid.weeks[i].instalment);
    const d: Decision = {
      id: `m${decisions.length + 1}`, borrowerId: id, at: new Date().toISOString(), officer: input.officer.trim(), loan: { ...input.loan },
      outcome: input.outcome, isOverride: input.outcome !== 'approve', policyVersion: policy.version,
      ...(schedule ? { recommendation: { amount: input.loan.principal, instalment: rinaAffordability().recommendedMaxInstalment!.value, schedule: moved ? 'fitted' : 'rigid' } } : {}),
      ...(input.final ? { final: input.final } : {}),
      ...(input.outcome !== 'approve' ? { reasonCode: input.reasonCode, reasonText: text } : {}),
    };
    decisions.push(d);
    return d;
  },
  async listDecisions() {
    return [...decisions].reverse();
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
  async getLedger(id) {
    requireBorrower(id);
    return id === RINA ? rinaLedger : { photos: [], entries: [] };
  },
  async getReconciliation(id) {
    requireBorrower(id);
    return id === RINA ? rinaReconciliation() : { candidates: [], summary: null };
  },
  async decideMatch(matchId, action) {
    if (matchId !== MOCK_MATCH) throw new ApiError(404, 'MATCH_NOT_FOUND', 'Candidate match not found.', { id: matchId });
    mockMatch = action === 'undo' ? undefined : { action, at: new Date().toISOString() };
    return rinaReconciliation();
  },
  pageImageUrl: () => undefined, // the viewer draws the synthetic page
};
