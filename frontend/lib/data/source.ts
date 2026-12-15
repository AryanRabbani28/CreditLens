import type {
  Affordability, BorrowerSummary, ConsentRecord, ConsentScope, Declaration, DeclarationInput, DocumentSummary,
  ForecastResponse, GivenBy, PolicyInput, PolicySettings,
} from './types';
import { httpSource } from './http';
import { mockSource } from './mock';

// ApiError lives in errors.ts so mock/http can import it without a cycle through this file.
export { ApiError } from './errors';

export interface DataSource {
  listBorrowers(): Promise<BorrowerSummary[]>;
  getBorrower(id: string): Promise<BorrowerSummary>;
  getForecast(id: string): Promise<ForecastResponse>;
  getAffordability(id: string): Promise<Affordability>;
  getPolicy(): Promise<PolicySettings>;
  putPolicy(input: PolicyInput): Promise<PolicySettings>;
  listDeclarations(id: string): Promise<Declaration[]>;
  createDeclaration(id: string, input: DeclarationInput): Promise<Declaration>;
  giveConsent(id: string, scope: ConsentScope, givenBy: GivenBy): Promise<ConsentRecord>;
  /** The password is used for this call only; implementations must not log or keep it. */
  uploadStatement(id: string, file: File, password?: string): Promise<DocumentSummary>;
}

export const dataSource: DataSource = process.env.NEXT_PUBLIC_DATA_SOURCE === 'http' ? httpSource : mockSource;
