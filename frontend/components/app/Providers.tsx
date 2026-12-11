'use client';
import * as React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiError } from '@/lib/data/source';
import { LangProvider, PrivacyProvider, type Lang } from '@/components/creditlens/util';
import type { Decision } from '@/lib/mock';

interface DemoState {
  newWeekUploaded: boolean; setNewWeekUploaded: (v: boolean) => void;
  passportRevoked: boolean; setPassportRevoked: (v: boolean) => void;
  decisions: Decision[]; addDecision: (d: Decision) => void;
}
const DemoCtx = React.createContext<DemoState | null>(null);
const SetLangCtx = React.createContext<(l: Lang) => void>(() => {});

export const useDemo = () => React.useContext(DemoCtx)!;
export const useSetLang = () => React.useContext(SetLangCtx);

/** Privacy, language and in-memory demo state. Nothing is stored. */
export function Providers({ children }: { children: React.ReactNode }) {
  const [lang, setLang] = React.useState<Lang>('en');
  const [newWeekUploaded, setNewWeekUploaded] = React.useState(false);
  const [passportRevoked, setPassportRevoked] = React.useState(false);
  const [decisions, setDecisions] = React.useState<Decision[]>([]);
  const [queryClient] = React.useState(() => new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: (count, err) => !(err instanceof ApiError && err.status >= 400 && err.status < 500) && count < 2,
      },
    },
  }));
  const addDecision = (d: Decision) => setDecisions((s) => [...s, d]);
  return (
    <QueryClientProvider client={queryClient}>
    <PrivacyProvider defaultEnabled>
      <LangProvider lang={lang}>
        <SetLangCtx.Provider value={setLang}>
          <DemoCtx.Provider value={{ newWeekUploaded, setNewWeekUploaded, passportRevoked, setPassportRevoked, decisions, addDecision }}>
            {children}
          </DemoCtx.Provider>
        </SetLangCtx.Provider>
      </LangProvider>
    </PrivacyProvider>
    </QueryClientProvider>
  );
}
