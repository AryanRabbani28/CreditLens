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

export const SourceRefSchema = z.discriminatedUnion('kind', [
  z.looseObject({
    kind: z.literal('statement_row'),
    documentId: z.string(),
    page: z.number(),
    rowIndex: z.number(),
    bbox: z.tuple([z.number(), z.number(), z.number(), z.number()]),
  }),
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

export const TracedValueSchema = z.looseObject({
  value: z.number(),
  unit: z.enum(['BDT', 'weeks', 'percent', 'count']),
  provenance: ProvenanceSchema,
  refs: z.array(SourceRefSchema),
  corrections: z.array(z.looseObject({ from: z.string(), to: z.string(), by: z.string(), at: z.string(), note: z.string().optional() })).optional(),
});
export type TracedValue = z.infer<typeof TracedValueSchema>;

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
