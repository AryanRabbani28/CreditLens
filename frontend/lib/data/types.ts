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
