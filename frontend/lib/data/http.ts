import { z } from 'zod';
import { ApiError } from './errors';
import type { DataSource } from './source';
import { BorrowerSummarySchema } from './types';

const BASE = (process.env.NEXT_PUBLIC_API_BASE_URL ?? '').replace(/\/+$/, '');

async function request<T>(path: string, schema: z.ZodType<T>): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, { headers: { Accept: 'application/json' } });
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
    const e = (json as { error?: { code?: unknown; message?: unknown } } | undefined)?.error;
    if (e && typeof e.code === 'string' && typeof e.message === 'string') throw new ApiError(res.status, e.code, e.message);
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

export const httpSource: DataSource = {
  listBorrowers: () => request('/borrowers', z.array(BorrowerSummarySchema)),
  getBorrower: (id) => request(`/borrowers/${encodeURIComponent(id)}`, BorrowerSummarySchema),
};
