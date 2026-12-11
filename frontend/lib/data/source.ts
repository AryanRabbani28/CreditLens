import type { BorrowerSummary } from './types';
import { httpSource } from './http';
import { mockSource } from './mock';

// ApiError lives in errors.ts so mock/http can import it without a cycle through this file.
export { ApiError } from './errors';

export interface DataSource {
  listBorrowers(): Promise<BorrowerSummary[]>;
  getBorrower(id: string): Promise<BorrowerSummary>;
}

export const dataSource: DataSource = process.env.NEXT_PUBLIC_DATA_SOURCE === 'http' ? httpSource : mockSource;
