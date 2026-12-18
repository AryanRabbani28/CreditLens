'use client';
import * as React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiError } from '@/lib/data/source';
import { LangProvider, PrivacyProvider, type Lang } from '@/components/creditlens/util';
import type { LoanTerms } from '@/lib/data/types';

interface DemoState {
  newWeekUploaded: boolean; setNewWeekUploaded: (v: boolean) => void;
  passportRevoked: boolean; setPassportRevoked: (v: boolean) => void;
  /** The loan under assessment, shared by the Schedule and Decision screens. */
  loan: LoanTerms; setLoan: (l: LoanTerms) => void;
}
const DemoCtx = React.createContext<DemoState | null>(null);
const SetLangCtx = React.createContext<(l: Lang) => void>(() => {});

export const useDemo = () => React.useContext(DemoCtx)!;

// The loan the demo walks through; the officer can change it on the Schedule screen.
export const DEMO_LOAN: LoanTerms = { principal: 20000, serviceCharge: 2400, tenorWeeks: 16 };
// ponytail: no officer login yet; every decision is recorded under the demo officer (avatar "TA").
export const OFFICER = 'Tania A.';
export const useSetLang = () => React.useContext(SetLangCtx);

/** Privacy, language and in-memory demo state. Nothing is stored. */
export function Providers({ children }: { children: React.ReactNode }) {
  const [lang, setLang] = React.useState<Lang>('en');
  const [newWeekUploaded, setNewWeekUploaded] = React.useState(false);
  const [passportRevoked, setPassportRevoked] = React.useState(false);
  const [loan, setLoan] = React.useState<LoanTerms>(DEMO_LOAN);
  const [queryClient] = React.useState(() => new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: (count, err) => !(err instanceof ApiError && err.status >= 400 && err.status < 500) && count < 2,
      },
    },
  }));
  return (
    <QueryClientProvider client={queryClient}>
    <PrivacyProvider defaultEnabled>
      <LangProvider lang={lang}>
        <SetLangCtx.Provider value={setLang}>
          <DemoCtx.Provider value={{ newWeekUploaded, setNewWeekUploaded, passportRevoked, setPassportRevoked, loan, setLoan }}>
            {children}
          </DemoCtx.Provider>
        </SetLangCtx.Provider>
      </LangProvider>
    </PrivacyProvider>
    </QueryClientProvider>
  );
}
