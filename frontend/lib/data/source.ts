import type {
  Affordability, AskAnswer, AskRequest, BorrowerSummary, ConsentRecord, ConsentScope, Decision, DecisionInput, Declaration, DeclarationInput, DocumentSummary,
  EvidenceMap, ForecastResponse, Ledger, LedgerBox, LedgerEntry, LedgerEntryInput, LedgerPhoto, LedgerRead, ModelCard, PassportExpiry, PassportField, PassportShare, PassportShareCreated, PublicPassport, ReconAction, Reconciliation, Alert, WeekReplay, GivenBy, LoanTerms, PolicyInput, PolicySettings, ScheduleResult, StatementPage, Transaction,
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
  getSchedule(id: string, terms: LoanTerms): Promise<ScheduleResult>;
  /** The server computes the recommendation; decisions are append-only. */
  createDecision(id: string, input: DecisionInput): Promise<Decision>;
  /** Every decision, newest first. */
  listDecisions(): Promise<Decision[]>;
  getPolicy(): Promise<PolicySettings>;
  putPolicy(input: PolicyInput): Promise<PolicySettings>;
  listDeclarations(id: string): Promise<Declaration[]>;
  createDeclaration(id: string, input: DeclarationInput): Promise<Declaration>;
  giveConsent(id: string, scope: ConsentScope, givenBy: GivenBy): Promise<ConsentRecord>;
  /** Ends the active consent of that scope; nothing is deleted. CONSENT_NOT_FOUND 404 when none is active. */
  withdrawConsent(id: string, scope: ConsentScope): Promise<void>;
  /** The password is used for this call only; implementations must not log or keep it. */
  uploadStatement(id: string, file: File, password?: string): Promise<DocumentSummary>;
  listTransactions(id: string): Promise<Transaction[]>;
  /** Appends a correction; the original category is kept. */
  recategorise(txId: string, category: string, note?: string): Promise<Transaction>;
  getStatementPage(docId: string, n: number): Promise<StatementPage>;
  getEvidenceMap(id: string): Promise<EvidenceMap>;
  /** Seeded halkhata pages and their entries, all declared. CONSENT_WITHDRAWN 403 after ledger consent is revoked. */
  getLedger(id: string): Promise<Ledger>;
  /** Stored without EXIF. CONSENT_REQUIRED 403 without ledger consent; UNSUPPORTED_FILE 415; FILE_TOO_LARGE 413. */
  uploadLedgerPhoto(id: string, file: File): Promise<LedgerPhoto>;
  /** Our model reads the amount inside the box. Saves nothing. MODEL_UNAVAILABLE 503 when the server has no model. */
  readLedgerAmount(photoId: string, box: LedgerBox): Promise<LedgerRead>;
  /** The officer's confirmed line, always declared; keeps what the model read next to it. */
  addLedgerEntry(photoId: string, input: LedgerEntryInput): Promise<LedgerEntry>;
  /** Candidate duplicates (best first) and the reconciled income over the ledger's dates. */
  getReconciliation(id: string): Promise<Reconciliation>;
  /** Appends an officer action; returns the whole reconciliation. ALREADY_MATCHED 409 if a side is confirmed elsewhere. */
  decideMatch(matchId: string, action: ReconAction): Promise<Reconciliation>;
  /** Open alerts, computed on request: pressure weeks against the agreed schedule, and stale records. */
  listAlerts(id: string): Promise<Alert[]>;
  /** Demo only: adds Rina's prepared synthetic week through the parser and returns what it changed. WEEK_ALREADY_ADDED 409 once it is in. */
  replayWeek(): Promise<WeekReplay>;
  /** Demo only: deletes every decision, upload and officer action and loads the seed again. */
  resetDemo(): Promise<{ borrowers: number }>;
  /** Evaluation results on synthetic borrowers; evaluatedAt null while evaluation is pending. */
  getModelCard(): Promise<ModelCard>;
  /** Shares newest first; never includes a token. */
  listShares(id: string): Promise<PassportShare[]>;
  /** The token is in this response only; the server keeps just its hash. */
  createShare(id: string, fields: PassportField[], expiresIn: PassportExpiry): Promise<PassportShareCreated>;
  /** Revoking twice keeps the first time. SHARE_NOT_FOUND 404. */
  revokeShare(shareId: string): Promise<PassportShare>;
  /** Records a view. PASSPORT_NOT_FOUND 404, PASSPORT_REVOKED or PASSPORT_EXPIRED 410, CONSENT_WITHDRAWN 403. */
  viewPassport(token: string): Promise<PublicPassport>;
  /** Calls Gemini live; serves a stored answer (`source: 'saved'`) only when the live call fails. AI_UNAVAILABLE 503 when neither works. */
  ask(id: string, req: AskRequest): Promise<AskAnswer>;
  /** Image for <img src>. `masked: false` is the raw page and must never be used in privacy mode. undefined = draw the synthetic page. */
  pageImageUrl(page: StatementPage, masked: boolean): string | undefined;
}

export const dataSource: DataSource = process.env.NEXT_PUBLIC_DATA_SOURCE === 'http' ? httpSource : mockSource;
