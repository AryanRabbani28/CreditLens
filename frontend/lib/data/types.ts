import { z } from 'zod';

export const BorrowerStatusSchema = z.enum(['healthy', 'watch', 'alert', 'stale', 'insufficient_evidence', 'new']);
export type BorrowerStatus = z.infer<typeof BorrowerStatusSchema>;

export const BorrowerSummarySchema = z.looseObject({
  id: z.string(),
  name: z.string(),
  occupation: z.string(),
  area: z.string(),
  status: BorrowerStatusSchema,
  lastUpdated: z.string(),
  daysSinceUpdate: z.number(),
  openAlerts: z.number(),
  nextInstalment: z.object({ date: z.string(), amount: z.number() }).optional(),
  leanWeeksNext4: z.number(),
  synthetic: z.boolean(),
});
export type BorrowerSummary = z.infer<typeof BorrowerSummarySchema>;

export const DocumentWarningSchema = z.looseObject({
  code: z.string(),
  page: z.number().optional(),
  rowIndex: z.number().optional(),
});
export type DocumentWarning = z.infer<typeof DocumentWarningSchema>;

export const DocumentSummarySchema = z.looseObject({
  documentId: z.string(),
  pageCount: z.number(),
  rowCount: z.number(),
  dateFrom: z.string(),
  dateTo: z.string(),
  warnings: z.array(DocumentWarningSchema),
});
export type DocumentSummary = z.infer<typeof DocumentSummarySchema>;

export const ProvenanceSchema = z.enum(['observed', 'declared', 'inferred', 'forecast']);
export type Provenance = z.infer<typeof ProvenanceSchema>;

const BboxSchema = z.tuple([z.number(), z.number(), z.number(), z.number()]);
export const StatementRowRefSchema = z.looseObject({
  kind: z.literal('statement_row'),
  documentId: z.string(),
  page: z.number(),
  rowIndex: z.number(),
  bbox: BboxSchema, // PDF points, top-left origin
});

export type StatementRowRef = z.infer<typeof StatementRowRefSchema>;

export const SourceRefSchema = z.discriminatedUnion('kind', [
  StatementRowRefSchema,
  z.looseObject({
    kind: z.literal('ledger_entry'),
    photoId: z.string(),
    entryId: z.string(),
    marker: z.object({ x: z.number(), y: z.number() }).optional(),
  }),
  z.looseObject({
    kind: z.literal('declaration'),
    declarationId: z.string(),
    declaredBy: z.enum(['borrower', 'officer']),
    declaredAt: z.string(),
  }),
  z.looseObject({
    kind: z.literal('model'),
    modelId: z.string(),
    version: z.string(),
    quantile: z.enum(['p25', 'p50', 'p75']).optional(),
    inputs: z.array(z.unknown()), // nested SourceRefs; not walked here
    assumptions: z.array(z.string()),
  }),
]);
export type SourceRef = z.infer<typeof SourceRefSchema>;

export const CorrectionSchema = z.looseObject({ from: z.string(), to: z.string(), by: z.string(), at: z.string(), note: z.string().optional() });
export type Correction = z.infer<typeof CorrectionSchema>;

export const TracedValueSchema = z.looseObject({
  value: z.number(),
  unit: z.enum(['BDT', 'weeks', 'percent', 'count']),
  provenance: ProvenanceSchema,
  refs: z.array(SourceRefSchema),
  corrections: z.array(CorrectionSchema).optional(),
});
export type TracedValue = z.infer<typeof TracedValueSchema>;

export const TransactionSchema = z.looseObject({
  id: z.string(),
  date: z.string(),
  description: z.string(),
  amount: z.number(),
  direction: z.enum(['in', 'out']),
  category: z.string(), // effective: the latest correction, else the original
  categoryConfidence: z.number().nullable(),
  categoryReason: z.string().nullable(),
  provenance: ProvenanceSchema,
  source: StatementRowRefSchema,
  flags: z.array(z.string()),
  corrections: z.array(CorrectionSchema), // oldest first
});
export type Transaction = z.infer<typeof TransactionSchema>;

// Halkhata: no url until ledger upload exists, so the viewer draws the labelled AI-generated placeholder.
export const LedgerPhotoSchema = z.looseObject({
  id: z.string(),
  width: z.number(),
  height: z.number(),
  takenAt: z.string(),
  synthetic: z.boolean(),
  url: z.string().optional(),
});
export type LedgerPhoto = z.infer<typeof LedgerPhotoSchema>;

export const LedgerEntrySchema = z.looseObject({
  id: z.string(),
  photoId: z.string(),
  n: z.number(), // line number on the page
  date: z.string(),
  amount: z.number(),
  type: z.enum(['income', 'expense', 'credit_given', 'repayment_received']),
  note: z.string().nullable(),
  marker: z.object({ x: z.number(), y: z.number() }), // 0-1 of the photo
  provenance: z.literal('declared'), // a photo shows what was written, not that it is true
  // what the model read, when the officer used it; `amount` is what the officer confirmed
  reading: z.object({ text: z.string(), confidence: z.number(), model: z.string() }).nullish(),
});
export type LedgerEntry = z.infer<typeof LedgerEntrySchema>;

/** x0, y0, x1, y1 as 0-1 of the photo. */
export type LedgerBox = [number, number, number, number];

export const LedgerReadSchema = z.object({
  text: z.string(), // digits as read, '' when none were found
  value: z.number().nullable(),
  confidence: z.number(), // the weakest digit's
  digits: z.array(z.object({ digit: z.number(), confidence: z.number(), box: z.array(z.number()) })),
  model: z.object({ name: z.string(), testAccuracy: z.number() }),
});
export type LedgerRead = z.infer<typeof LedgerReadSchema>;

export interface LedgerEntryInput {
  date: string;
  amount: number; // taka, as the officer confirmed it
  type: LedgerEntry['type'];
  note?: string;
  box: LedgerBox;
  reading?: { text: string; confidence: number; model: string }; // LedgerRead.model.name of the reading
}

export const LedgerSchema = z.object({ photos: z.array(LedgerPhotoSchema), entries: z.array(LedgerEntrySchema) });
export type Ledger = z.infer<typeof LedgerSchema>;

// Reconciliation: candidate duplicates between ledger lines and bKash rows. Nothing merges until the officer confirms.
export const ReconStatusSchema = z.enum(['pending', 'confirmed', 'rejected']);
export type ReconStatus = z.infer<typeof ReconStatusSchema>;
export type ReconAction = 'confirm' | 'reject' | 'undo';

export const ReconCandidateSchema = z.looseObject({
  id: z.string(),
  score: z.number(), // ranks candidates; not a probability
  daysApart: z.number(),
  reasons: z.array(z.object({ en: z.string(), bn: z.string() })),
  digital: z.looseObject({
    id: z.string(), date: z.string(), amount: z.number(), direction: z.enum(['in', 'out']), description: z.string(),
    provenance: z.literal('observed'), source: StatementRowRefSchema,
  }),
  ledger: z.looseObject({
    id: z.string(), n: z.number(), date: z.string(), amount: z.number(), type: LedgerEntrySchema.shape.type,
    note: z.string().nullable(), provenance: z.literal('declared'), source: SourceRefSchema,
  }),
  status: ReconStatusSchema,
  decidedBy: z.string().nullable(),
  decidedAt: z.string().nullable(),
});
export type ReconCandidate = z.infer<typeof ReconCandidateSchema>;

export const ReconciliationSchema = z.object({
  candidates: z.array(ReconCandidateSchema),
  summary: z.object({
    dateFrom: z.string(), dateTo: z.string(),
    digitalIncome: TracedValueSchema, ledgerIncome: TracedValueSchema,
    confirmedDuplicates: TracedValueSchema, reconciledIncome: TracedValueSchema,
  }).nullable(), // null when the borrower has no ledger pages
});
export type Reconciliation = z.infer<typeof ReconciliationSchema>;

// Alerts are computed on request from rules over computed facts; text is template-built, never by an LLM.
const PairSchema = z.object({ en: z.string(), bn: z.string() });
export const AlertSchema = z.looseObject({
  id: z.string(),
  type: z.enum(['pressure_week', 'stale_records']),
  triggeredAt: z.string(),
  message: PairSchema,
  rule: PairSchema, // the rule that fired, with threshold and window
  facts: z.array(PairSchema),
  refs: z.array(SourceRefSchema).min(1), // an alert never appears without a source
  weeks: z.array(z.object({ weekStart: z.string(), instalment: z.number(), capacityP25: z.number() })).optional(),
});
export type Alert = z.infer<typeof AlertSchema>;

// Demo controls: the prepared synthetic week and what it changed, each line with its sources.
export const ChangeLineSchema = z.looseObject({
  key: z.enum(['records', 'recommended', 'capacity', 'pressure']),
  area: PairSchema, before: PairSchema, after: PairSchema,
  tone: z.enum(['info', 'warning', 'critical', 'positive']),
  refs: z.array(SourceRefSchema).min(1),
  value: z.number().nullable(), // the new figure, for the evidence drawer; null without evidence
  unit: z.enum(['BDT', 'count', 'weeks']),
});
export type ChangeLine = z.infer<typeof ChangeLineSchema>;
export const WeekReplaySchema = z.looseObject({ document: DocumentSummarySchema, changes: z.array(ChangeLineSchema) });
export type WeekReplay = z.infer<typeof WeekReplaySchema>;
export const DemoResetSchema = z.looseObject({ borrowers: z.number() });

export const StatementPageSchema = z.looseObject({
  documentId: z.string(),
  page: z.number(),
  imageUrl: z.string(), // relative to the API base
  widthPt: z.number(),
  heightPt: z.number(),
  piiBoxes: z.array(BboxSchema),
});
export type StatementPage = z.infer<typeof StatementPageSchema>;

export const WeeklyPointSchema = z.looseObject({
  weekStart: z.string(),
  inflow: TracedValueSchema,
  outflow: TracedValueSchema,
  net: TracedValueSchema,
  lean: z.boolean(),
});
export type WeeklyPoint = z.infer<typeof WeeklyPointSchema>;

export const MonthlyPointSchema = z.looseObject({
  monthStart: z.string(),
  inflow: TracedValueSchema,
  outflow: TracedValueSchema,
  net: TracedValueSchema,
});
export type MonthlyPoint = z.infer<typeof MonthlyPointSchema>;

export const EvidenceMapSchema = z.looseObject({
  dateFrom: z.string().nullable(),
  dateTo: z.string().nullable(),
  weeksOfRecords: z.number(),
  leanThreshold: z.number().nullable(),
  coverage: z.looseObject({ observed: z.number(), declared: z.number() }).nullable(),
  weekly: z.array(WeeklyPointSchema),
  monthly: z.array(MonthlyPointSchema),
  summary: z.looseObject({
    avgWeeklyIncome: TracedValueSchema.nullable(),
    volatility: TracedValueSchema.nullable(),
    leanWeeks: TracedValueSchema.nullable(),
    obligations: TracedValueSchema.nullable(),
  }),
});
export type EvidenceMap = z.infer<typeof EvidenceMapSchema>;

export const ForecastPointSchema = z.looseObject({
  weekStart: z.string(),
  horizon: z.number(),
  p25: z.number(),
  p50: z.number(),
  p75: z.number(),
  baseline: z.number(),
  baselineSeasonal: z.number().nullish(),
  zone: z.enum(['actionable', 'higher_uncertainty', 'illustrative']),
  band: z.enum(['empirical', 'insufficient_residuals']),
  provenance: z.literal('forecast'),
});
export type ForecastPoint = z.infer<typeof ForecastPointSchema>;

export const ForecastResponseSchema = z.looseObject({
  historyWeeks: z.number(),
  model: z.looseObject({ id: z.string(), version: z.string() }),
  history: z.array(z.looseObject({ weekStart: z.string(), value: z.number(), provenance: z.literal('observed') })),
  points: z.array(ForecastPointSchema),
});
export type ForecastResponse = z.infer<typeof ForecastResponseSchema>;

export const AffordabilityStepSchema = z.looseObject({
  key: z.string(),
  label: z.string(),
  kind: z.enum(['start', 'plus', 'minus', 'subtotal', 'cap', 'result']),
  value: TracedValueSchema,
  note: z.string().optional(),
});
export type AffordabilityStep = z.infer<typeof AffordabilityStepSchema>;

export const AffordabilitySchema = z.looseObject({
  status: z.enum(['ok', 'insufficient_evidence']),
  message: z.string().optional(),
  missing: z.array(z.string()).optional(),
  steps: z.array(AffordabilityStepSchema).optional(),
  recommendedMaxInstalment: TracedValueSchema.optional(),
  instalmentLines: z.array(z.looseObject({
    lender: z.string(),
    weeklyAmount: z.number(),
    provenance: z.enum(['observed', 'declared']),
    excluded: z.boolean(),
    reason: z.string().optional(),
  })).optional(),
  policyVersion: z.string(),
});
export type Affordability = z.infer<typeof AffordabilitySchema>;

export const ScheduleOptionSchema = z.looseObject({
  kind: z.enum(['rigid', 'fitted']),
  weeks: z.array(z.looseObject({
    weekStart: z.string(),
    instalment: z.number(),
    capacityP25: z.number(), // that week's P25 business income minus the affordability deductions
    pressure: z.boolean(),
  })),
  totals: z.looseObject({ principal: z.number(), serviceCharge: z.number(), totalRepayment: z.number(), maturity: z.string() }),
  pressureWeeks: z.number(),
});
export type ScheduleOption = z.infer<typeof ScheduleOptionSchema>;

export const ScheduleResultSchema = z.looseObject({
  feasible: z.boolean(),
  rigid: ScheduleOptionSchema,
  fitted: ScheduleOptionSchema.optional(), // absent when the equal instalment breaks the lender's min or max
  constraints: z.array(z.string()),
  message: z.string().optional(), // set when no schedule within lender limits avoids pressure weeks
  policyVersion: z.string(),
});
export type ScheduleResult = z.infer<typeof ScheduleResultSchema>;
export interface LoanTerms { principal: number; serviceCharge: number; tenorWeeks: number }

// ---- Ask CreditLens ----
const BilingualSchema = z.looseObject({ en: z.string(), bn: z.string() });
export interface AskRequest { question: string; lang: 'en' | 'bn'; loan: LoanTerms }
export const AskAnswerSchema = z.looseObject({
  status: z.enum(['verified', 'unverified', 'declined']),
  reason: z.enum(['UNCITED_SENTENCE', 'UNKNOWN_FACT', 'UNKNOWN_NUMBER', 'NUMBER_WORD', 'BANNED_PHRASE', 'WRONG_LANGUAGE', 'NO_ANSWER']).optional(),
  declineReason: z.enum(['decision', 'out_of_scope']).optional(),
  source: z.enum(['live', 'saved']),
  lang: z.enum(['en', 'bn']),
  sentences: z.array(z.looseObject({ text: z.string(), factIds: z.array(z.string()) })),
  facts: z.array(z.looseObject({ id: z.string(), text: BilingualSchema })),
  toolCalls: z.array(z.looseObject({ name: z.enum(['get_assessment', 'try_loan_terms', 'get_alerts']), label: BilingualSchema, factIds: z.array(z.string()) })),
  checks: z.looseObject({ sentences: z.number(), verified: z.number() }),
  model: z.string(),
  latencyMs: z.number(),
  tokens: z.number().nullable(),
  answeredAt: z.string(),
});
export type AskAnswer = z.infer<typeof AskAnswerSchema>;

export const OutcomeSchema = z.enum(['approve', 'modify', 'decline']);
export type Outcome = z.infer<typeof OutcomeSchema>;
const DecisionTermsSchema = z.looseObject({ amount: z.number(), instalment: z.number(), schedule: z.enum(['rigid', 'fitted']) });
export type DecisionTerms = z.infer<typeof DecisionTermsSchema>;

export const DecisionSchema = z.looseObject({
  id: z.string(),
  borrowerId: z.string(),
  at: z.string(),
  officer: z.string(),
  loan: z.looseObject({ principal: z.number(), serviceCharge: z.number(), tenorWeeks: z.number() }),
  recommendation: DecisionTermsSchema.optional(), // computed by the server; absent when evidence was insufficient
  outcome: OutcomeSchema,
  final: DecisionTermsSchema.optional(), // modify only
  reasonCode: z.string().optional(),
  reasonText: z.string().optional(),
  isOverride: z.boolean(),
  policyVersion: z.string(),
});
export type Decision = z.infer<typeof DecisionSchema>;
export interface DecisionInput {
  loan: LoanTerms; outcome: Outcome; officer: string;
  final?: { amount: number; instalment: number; schedule: 'rigid' | 'fitted' };
  reasonCode?: string; reasonText?: string;
}

export const PolicySettingsSchema = z.looseObject({
  version: z.string(),
  createdAt: z.string().nullable(),
  bufferPct: z.number(),
  capPct: z.number(),
  capAbs: z.number().nullable(),
  minInstalment: z.number(),
  maxInstalment: z.number(),
  maxWeeklyShift: z.number(),
  tenorMinWeeks: z.number(),
  tenorMaxWeeks: z.number(),
});
export type PolicySettings = z.infer<typeof PolicySettingsSchema>;

export const DeclarationSchema = z.looseObject({
  id: z.string(),
  borrowerId: z.string(),
  kind: z.enum(['household_expense', 'business_expense', 'obligation', 'other_income']),
  amount: z.number(),
  frequency: z.enum(['weekly', 'monthly']),
  lender: z.string().optional(),
  remainingInstalments: z.number().optional(),
  earner: z.enum(['spouse', 'child', 'parent', 'other']).optional(),
  source: z.enum(['wage', 'remittance', 'allowance', 'other']).optional(),
  declaredBy: z.enum(['borrower', 'officer']),
  declaredAt: z.string(),
});
export type Declaration = z.infer<typeof DeclarationSchema>;

export const ConsentScopeSchema = z.enum(['statements', 'ledger', 'passport']);
export type ConsentScope = z.infer<typeof ConsentScopeSchema>;
export const GivenBySchema = z.enum(['borrower', 'officer']);
export type GivenBy = z.infer<typeof GivenBySchema>;

export const ConsentRecordSchema = z.looseObject({
  id: z.string(),
  scope: ConsentScopeSchema,
  givenBy: GivenBySchema,
  givenAt: z.string(),
});
export type ConsentRecord = z.infer<typeof ConsentRecordSchema>;

// looseObject types carry an index signature that makes a plain Omit collapse to it; drop it first.
type Known<T> = { [K in keyof T as string extends K ? never : K]: T[K] };
export type PolicyInput = Omit<Known<PolicySettings>, 'version' | 'createdAt'>;
export type DeclarationInput = Omit<Known<Declaration>, 'id' | 'borrowerId' | 'declaredAt'>;

export const BucketSchema = z.enum(['1-4', '5-12']);

/** Measured on synthetic borrowers only. evaluatedAt null = evaluation pending: show no numbers. */
export const ModelCardSchema = z.looseObject({
  synthetic: z.boolean(),
  evaluatedAt: z.string().nullable(),
  commit: z.string().nullable(),
  engineClean: z.boolean().nullable(),
  seeds: z.array(z.number()).nullable(),
  borrowers: z.number(),
  weeks: z.number(),
  forecastPoints: z.number(),
  dataStart: z.string().nullable(),
  dataEnd: z.string().nullable(),
  models: z.array(z.looseObject({
    id: z.enum(['recent_median', 'seasonal_naive_event', 'residual_quantile_p50']),
    kind: z.enum(['baseline', 'quantile']),
    version: z.string().nullish(),
  })),
  /** Mean absolute error of weekly business income, BDT. Lower is better. */
  accuracy: z.array(z.looseObject({ modelId: z.string(), horizon: BucketSchema, metric: z.literal('mae_bdt'), value: z.number() })),
  /** Share of held-out weeks with actual income above the quantile (target and observed, 0–1). */
  calibration: z.array(z.looseObject({ quantile: z.enum(['p25', 'p50', 'p75']), target: z.number(), observed: z.number() })),
  pressure: z.array(z.looseObject({
    rule: z.enum(['p25', 'recent_median']), horizon: BucketSchema,
    recall: z.number().nullable(), precision: z.number().nullable(), pressureWeeks: z.number(), flaggedWeeks: z.number(),
  })),
  /** Halkhata reader: dataset test scores and a small team-written photo test. null = no reader model installed. */
  ledgerReader: z.looseObject({
    evaluatedAt: z.string().nullable(), // photo test date; null = not measured
    pages: z.number(),
    amounts: z.number(),
    readers: z.array(z.looseObject({
      model: z.enum(['bangla_amounts', 'bangla_digits']),
      inUse: z.boolean(),
      /** What `test` counts: whole synthetic amounts or single digits read exactly, by writers the model never saw. */
      testUnit: z.enum(['amount', 'digit']),
      test: z.number(),
      realExact: z.number().nullable(),
      realConfident: z.number().nullable(), // readings at confidence >= 0.75
      realConfidentRight: z.number().nullable(),
    })),
  }).nullish(),
});
export type ModelCard = z.infer<typeof ModelCardSchema>;

export const PassportFieldSchema = z.enum(['income', 'lean', 'obligations', 'history', 'identity']);
export type PassportField = z.infer<typeof PassportFieldSchema>;
export type PassportExpiry = '24h' | '7d' | '30d';

/** A borrower's share link. The token is never listed: only PassportShareCreated carries it, once. */
export const PassportShareSchema = z.looseObject({
  id: z.string(),
  fields: z.array(PassportFieldSchema),
  createdAt: z.string(),
  expiresAt: z.string(),
  revokedAt: z.string().nullable(),
  status: z.enum(['active', 'expired', 'revoked']),
  views: z.number(),
  accessLog: z.array(z.object({ at: z.string() })),
});
export type PassportShare = z.infer<typeof PassportShareSchema>;
export const PassportShareCreatedSchema = PassportShareSchema.extend({ token: z.string() });
export type PassportShareCreated = z.infer<typeof PassportShareCreatedSchema>;

/** What a lender sees: summary figures with provenance, no rows. value null = no statement records. */
export const PublicPassportSchema = z.looseObject({
  synthetic: z.boolean(),
  sharedAt: z.string(),
  expiresAt: z.string(),
  asOf: z.string().nullable(),
  figures: z.array(z.looseObject({
    id: PassportFieldSchema,
    provenance: z.enum(['observed', 'declared', 'inferred']),
    value: z.number().nullish(),
    unit: z.enum(['BDT', 'weeks']).nullish(),
    of: z.number().nullish(),
    name: z.string().nullish(),
    area: z.string().nullish(),
  })),
});
export type PublicPassport = z.infer<typeof PublicPassportSchema>;
