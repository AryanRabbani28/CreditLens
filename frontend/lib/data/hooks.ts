'use client';
import * as React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ApiError, dataSource } from './source';
import type { AskRequest, ConsentScope, ReconAction, DecisionInput, LedgerBox, LedgerEntryInput, DeclarationInput, DocumentSummary, GivenBy, LoanTerms, PassportExpiry, PassportField, PolicyInput } from './types';

export const useBorrowers = () => useQuery({ queryKey: ['borrowers'], queryFn: () => dataSource.listBorrowers() });
export const useBorrower = (id: string) => useQuery({ queryKey: ['borrowers', id], queryFn: () => dataSource.getBorrower(id) });
// INSUFFICIENT_EVIDENCE is a 422: the QueryClient retry rule in Providers.tsx skips every 4xx.
export const useForecast = (id: string) => useQuery({ queryKey: ['forecast', id], queryFn: () => dataSource.getForecast(id) });
export const useAffordability = (id: string) => useQuery({ queryKey: ['affordability', id], queryFn: () => dataSource.getAffordability(id) });
export const useSchedule = (id: string, terms: LoanTerms) =>
  useQuery({ queryKey: ['schedule', id, terms], queryFn: () => dataSource.getSchedule(id, terms) });
export const useDecisions = () => useQuery({ queryKey: ['decisions'], queryFn: () => dataSource.listDecisions() });
export const usePolicy = () => useQuery({ queryKey: ['policy'], queryFn: () => dataSource.getPolicy() });
export const useDeclarations = (id: string) => useQuery({ queryKey: ['declarations', id], queryFn: () => dataSource.listDeclarations(id) });
export const useTransactions = (id: string) => useQuery({ queryKey: ['transactions', id], queryFn: () => dataSource.listTransactions(id) });
export const useEvidenceMap = (id: string) => useQuery({ queryKey: ['evidence-map', id], queryFn: () => dataSource.getEvidenceMap(id) });
export const useLedger = (id: string) => useQuery({ queryKey: ['ledger', id], queryFn: () => dataSource.getLedger(id) });
export const useReconciliation = (id: string) => useQuery({ queryKey: ['reconciliation', id], queryFn: () => dataSource.getReconciliation(id) });
export const useAlerts = (id: string) => useQuery({ queryKey: ['alerts', id], queryFn: () => dataSource.listAlerts(id) });
export const useModelCard = () => useQuery({ queryKey: ['model-card'], queryFn: () => dataSource.getModelCard() });
export const useStatementPage = (docId?: string, n?: number) =>
  useQuery({ queryKey: ['statement-page', docId, n], queryFn: () => dataSource.getStatementPage(docId!, n!), enabled: docId !== undefined && n !== undefined });

export function useSavePolicy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: PolicyInput) => dataSource.putPolicy(input),
    onSuccess: () => Promise.all(['policy', 'affordability', 'schedule', 'alerts'].map((k) => qc.invalidateQueries({ queryKey: [k] }))),
  });
}

export function useCreateDecision(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: DecisionInput) => dataSource.createDecision(id, input),
    onSuccess: () => Promise.all(['decisions', 'alerts', 'borrowers'].map((k) => qc.invalidateQueries({ queryKey: [k] }))),
  });
}

/** Demo controls change everything server-side, so every cached query is refetched. */
export function useReplayWeek() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: () => dataSource.replayWeek(), onSuccess: () => qc.invalidateQueries() });
}

export function useResetDemo() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: () => dataSource.resetDemo(), onSuccess: () => qc.invalidateQueries() });
}

export function useCreateDeclaration(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: DeclarationInput) => dataSource.createDeclaration(id, input),
    onSuccess: () => Promise.all([
      ...['declarations', 'affordability', 'schedule'].map((k) => qc.invalidateQueries({ queryKey: [k, id] })),
      qc.invalidateQueries({ queryKey: ['borrowers'] }),
    ]),
  });
}

export function useRecategorise(borrowerId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { txId: string; category: string; note?: string }) => dataSource.recategorise(v.txId, v.category, v.note),
    onSuccess: () => Promise.all([
      ...['transactions', 'evidence-map', 'forecast', 'affordability', 'schedule'].map((k) => qc.invalidateQueries({ queryKey: [k, borrowerId] })),
      qc.invalidateQueries({ queryKey: ['borrowers'] }),
    ]),
  });
}

/** The latest answer is `data`; there is no history and nothing to invalidate. */
export const useAsk = (id: string) => useMutation({ mutationFn: (req: AskRequest) => dataSource.ask(id, req) });

export const useGiveConsent = (id: string) =>
  useMutation({ mutationFn: (v: { scope: ConsentScope; givenBy: GivenBy }) => dataSource.giveConsent(id, v.scope, v.givenBy) });

/** Withdraws what useGiveIntakeConsent recorded. A scope with no active consent is already withdrawn. Withdrawal changes what the server serves, so every cached query is refetched. */
export function useWithdrawIntakeConsent(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      for (const scope of ['statements', 'ledger'] as const) {
        await dataSource.withdrawConsent(id, scope).catch((e) => { if (!(e instanceof ApiError && e.code === 'CONSENT_NOT_FOUND')) throw e; });
      }
    },
    onSuccess: () => qc.invalidateQueries(),
  });
}

/**
 * Not useMutation: TanStack keeps mutation variables in its cache, which would keep the statement
 * password in client state. Here the password is only an argument passed straight to the data source.
 */
export function useUploadStatement(id: string) {
  const qc = useQueryClient();
  const [isPending, setPending] = React.useState(false);
  const [error, setError] = React.useState<unknown>();
  const [data, setData] = React.useState<DocumentSummary>();

  const upload = async (file: File, password?: string): Promise<DocumentSummary | undefined> => {
    setPending(true);
    setError(undefined);
    try {
      const summary = await dataSource.uploadStatement(id, file, password);
      setData(summary);
      await Promise.all(['forecast', 'affordability', 'schedule'].map((k) => qc.invalidateQueries({ queryKey: [k, id] })));
      await qc.invalidateQueries({ queryKey: ['borrowers'] });
      return summary;
    } catch (e) {
      setError(e);
      return undefined;
    } finally {
      setPending(false);
    }
  };
  const reset = () => { setError(undefined); setData(undefined); };
  return { upload, isPending, error, data, reset };
}

export function useDecideMatch(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ matchId, action }: { matchId: string; action: ReconAction }) => dataSource.decideMatch(matchId, action),
    onSuccess: (data) => {
      qc.setQueryData(['reconciliation', id], data);
      return qc.invalidateQueries({ queryKey: ['borrowers'] });
    },
  });
}

/** Polls while the page is open, so a lender's view shows up in the access log during the demo. */
export const usePassportShares = (id: string) =>
  useQuery({ queryKey: ['passport-shares', id], queryFn: () => dataSource.listShares(id), refetchInterval: 5000 });

export function useCreateShare(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ fields, expiresIn }: { fields: PassportField[]; expiresIn: PassportExpiry }) => dataSource.createShare(id, fields, expiresIn),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['passport-shares', id] }),
  });
}

export function useRevokeShare(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (shareId: string) => dataSource.revokeShare(shareId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['passport-shares', id] }),
  });
}

/** Each request records a view: load once per page load, never on focus or retry. */
export const usePublicPassport = (token: string | null) =>
  useQuery({
    queryKey: ['public-passport', token], queryFn: () => dataSource.viewPassport(token!), enabled: !!token,
    staleTime: Infinity, gcTime: Infinity, retry: false, refetchOnWindowFocus: false, refetchOnReconnect: false,
  });

export function useUploadLedgerPhoto(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => dataSource.uploadLedgerPhoto(id, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['ledger', id] }),
  });
}

/** Reading saves nothing, so it is a mutation the officer triggers, not a cached query. */
export function useReadLedgerAmount() {
  return useMutation({ mutationFn: ({ photoId, box }: { photoId: string; box: LedgerBox }) => dataSource.readLedgerAmount(photoId, box) });
}

export function useAddLedgerEntry(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ photoId, input }: { photoId: string; input: LedgerEntryInput }) => dataSource.addLedgerEntry(photoId, input),
    onSuccess: () => Promise.all([
      ...['ledger', 'reconciliation', 'evidence-map'].map((k) => qc.invalidateQueries({ queryKey: [k, id] })),
      qc.invalidateQueries({ queryKey: ['borrowers'] }),
    ]),
  });
}

/** The intake consent covers statements and ledger photos (the text read to the borrower names both), so both are recorded. */
export function useGiveIntakeConsent(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (givenBy: GivenBy) => {
      const statements = await dataSource.giveConsent(id, 'statements', givenBy);
      await dataSource.giveConsent(id, 'ledger', givenBy);
      return statements;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['borrowers'] }),
  });
}
