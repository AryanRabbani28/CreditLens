import { z } from 'zod';
import { ApiError } from './errors';
import type { DataSource } from './source';
import {
  AffordabilitySchema, AskAnswerSchema, BorrowerSummarySchema, ConsentRecordSchema, DecisionSchema, DeclarationSchema, DocumentSummarySchema,
  EvidenceMapSchema, ForecastResponseSchema, LedgerEntrySchema, LedgerPhotoSchema, LedgerReadSchema, LedgerSchema, ModelCardSchema, PassportShareCreatedSchema, PassportShareSchema, PublicPassportSchema, ReconciliationSchema, AlertSchema, WeekReplaySchema, DemoResetSchema, PolicySettingsSchema, ScheduleResultSchema, StatementPageSchema, TransactionSchema,
} from './types';

const BASE = (process.env.NEXT_PUBLIC_API_BASE_URL ?? '').replace(/\/+$/, '');
// uploaded ledger photos come with an API path; <img src> needs the server's address in front
const withBase = <P extends { url?: string }>(p: P): P => (p.url ? { ...p, url: BASE + p.url } : p);

interface Init { method?: string; body?: object | FormData }

async function request<T>(path: string, schema: z.ZodType<T>, init: Init = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  let body: FormData | string | undefined;
  if (init.body instanceof FormData) {
    body = init.body; // the browser sets the multipart boundary
  } else if (init.body) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(init.body);
  }
  let res: Response;
  try {
    res = await fetch(BASE + path, { method: init.method, headers, body });
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Could not reach the server.');
  }
  let json: unknown;
  try {
    json = await res.json();
  } catch {
    json = undefined;
  }
  if (!res.ok) {
    const e = (json as { error?: { code?: unknown; message?: unknown; details?: unknown } } | undefined)?.error;
    if (e && typeof e.code === 'string' && typeof e.message === 'string') {
      const details = e.details && typeof e.details === 'object' ? (e.details as Record<string, unknown>) : undefined;
      throw new ApiError(res.status, e.code, e.message, details);
    }
    throw new ApiError(res.status, 'HTTP_ERROR', `Request failed (${res.status}).`);
  }
  const parsed = schema.safeParse(json);
  if (!parsed.success) {
    // paths and messages only: values can contain PII
    console.error('Contract mismatch', path, parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`));
    throw new ApiError(200, 'CONTRACT_MISMATCH', 'The server response did not match the data contract.');
  }
  return parsed.data;
}

const b = (id: string) => `/borrowers/${encodeURIComponent(id)}`;

export const httpSource: DataSource = {
  listBorrowers: () => request('/borrowers', z.array(BorrowerSummarySchema)),
  getBorrower: (id) => request(b(id), BorrowerSummarySchema),
  getForecast: (id) => request(`${b(id)}/forecast`, ForecastResponseSchema),
  getAffordability: (id) => request(`${b(id)}/affordability`, AffordabilitySchema),
  getSchedule: (id, { principal, serviceCharge, tenorWeeks }) => {
    const q = new URLSearchParams({ principal: String(principal), serviceCharge: String(serviceCharge), tenorWeeks: String(tenorWeeks) });
    return request(`${b(id)}/schedule?${q}`, ScheduleResultSchema);
  },
  createDecision: (id, input) => request(`${b(id)}/decisions`, DecisionSchema, { method: 'POST', body: input }),
  listDecisions: () => request('/decisions/overrides', z.array(DecisionSchema)),
  getPolicy: () => request('/policy', PolicySettingsSchema),
  putPolicy: (input) => request('/policy', PolicySettingsSchema, { method: 'PUT', body: input }),
  listDeclarations: (id) => request(`${b(id)}/declarations`, z.array(DeclarationSchema)),
  createDeclaration: (id, input) => request(`${b(id)}/declarations`, DeclarationSchema, { method: 'POST', body: input }),
  giveConsent: (id, scope, givenBy) => request(`${b(id)}/consent`, ConsentRecordSchema, { method: 'POST', body: { scope, givenBy } }),
  withdrawConsent: (id, scope) => request(`${b(id)}/consent/${scope}`, z.undefined(), { method: 'DELETE' }), // 204, no body
  uploadStatement: (id, file, password) => {
    const form = new FormData();
    form.append('file', file);
    if (password) form.append('password', password);
    return request(`${b(id)}/documents`, DocumentSummarySchema, { method: 'POST', body: form });
  },
  listTransactions: (id) => request(`${b(id)}/transactions`, z.array(TransactionSchema)),
  recategorise: (txId, category, note) =>
    request(`/transactions/${encodeURIComponent(txId)}`, TransactionSchema, { method: 'PATCH', body: { category, ...(note ? { note } : {}) } }),
  getStatementPage: (docId, n) => request(`/documents/${encodeURIComponent(docId)}/pages/${n}`, StatementPageSchema),
  getEvidenceMap: (id) => request(`${b(id)}/evidence-map`, EvidenceMapSchema),
  getLedger: async (id) => {
    const ledger = await request(`${b(id)}/ledger`, LedgerSchema);
    return { ...ledger, photos: ledger.photos.map(withBase) };
  },
  uploadLedgerPhoto: async (id, file) => {
    const form = new FormData();
    form.append('file', file);
    return withBase(await request(`${b(id)}/ledger/photos`, LedgerPhotoSchema, { method: 'POST', body: form }));
  },
  readLedgerAmount: (photoId, box) =>
    request(`/ledger/photos/${encodeURIComponent(photoId)}/read`, LedgerReadSchema, { method: 'POST', body: { box } }),
  addLedgerEntry: (photoId, input) =>
    request(`/ledger/photos/${encodeURIComponent(photoId)}/entries`, LedgerEntrySchema, { method: 'POST', body: input }),
  getReconciliation: (id) => request(`${b(id)}/reconciliation`, ReconciliationSchema),
  decideMatch: (matchId, action) =>
    request(`/reconciliation/${encodeURIComponent(matchId)}`, ReconciliationSchema, { method: 'POST', body: { action } }),
  listAlerts: (id) => request(`${b(id)}/alerts`, z.array(AlertSchema)),
  replayWeek: () => request('/demo/replay-week', WeekReplaySchema, { method: 'POST' }),
  resetDemo: () => request('/demo/reset', DemoResetSchema, { method: 'POST' }),
  getModelCard: () => request('/model-card', ModelCardSchema),
  listShares: (id) => request(`${b(id)}/passport/shares`, z.array(PassportShareSchema)),
  createShare: (id, fields, expiresIn) => request(`${b(id)}/passport/shares`, PassportShareCreatedSchema, { method: 'POST', body: { fields, expiresIn } }),
  revokeShare: (shareId) => request(`/passport/shares/${encodeURIComponent(shareId)}`, PassportShareSchema, { method: 'DELETE' }),
  ask: (id, req) => request(`${b(id)}/ask`, AskAnswerSchema, { method: 'POST', body: req }),
  // POST, not GET /p/{token}: the token stays out of URLs and server access logs
  viewPassport: (token) => request('/p/view', PublicPassportSchema, { method: 'POST', body: { token } }),
  pageImageUrl: (page, masked) => BASE + page.imageUrl + (masked ? '' : '?masked=false'),
};
