'use client';
import * as React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { dataSource } from './source';
import type { ConsentScope, DeclarationInput, DocumentSummary, GivenBy, PolicyInput } from './types';

export const useBorrowers = () => useQuery({ queryKey: ['borrowers'], queryFn: () => dataSource.listBorrowers() });
export const useBorrower = (id: string) => useQuery({ queryKey: ['borrowers', id], queryFn: () => dataSource.getBorrower(id) });
// INSUFFICIENT_EVIDENCE is a 422: the QueryClient retry rule in Providers.tsx skips every 4xx.
export const useForecast = (id: string) => useQuery({ queryKey: ['forecast', id], queryFn: () => dataSource.getForecast(id) });
export const useAffordability = (id: string) => useQuery({ queryKey: ['affordability', id], queryFn: () => dataSource.getAffordability(id) });
export const usePolicy = () => useQuery({ queryKey: ['policy'], queryFn: () => dataSource.getPolicy() });
export const useDeclarations = (id: string) => useQuery({ queryKey: ['declarations', id], queryFn: () => dataSource.listDeclarations(id) });

export function useSavePolicy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: PolicyInput) => dataSource.putPolicy(input),
    onSuccess: () => Promise.all([qc.invalidateQueries({ queryKey: ['policy'] }), qc.invalidateQueries({ queryKey: ['affordability'] })]),
  });
}

export function useCreateDeclaration(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: DeclarationInput) => dataSource.createDeclaration(id, input),
    onSuccess: () => Promise.all([qc.invalidateQueries({ queryKey: ['declarations', id] }), qc.invalidateQueries({ queryKey: ['affordability', id] })]),
  });
}

export const useGiveConsent = (id: string) =>
  useMutation({ mutationFn: (v: { scope: ConsentScope; givenBy: GivenBy }) => dataSource.giveConsent(id, v.scope, v.givenBy) });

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
      await Promise.all(['forecast', 'affordability'].map((k) => qc.invalidateQueries({ queryKey: [k, id] })));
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
