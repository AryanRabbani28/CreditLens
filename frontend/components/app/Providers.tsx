'use client';
import * as React from 'react';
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
  const addDecision = (d: Decision) => setDecisions((s) => [...s, d]);
  return (
    <PrivacyProvider defaultEnabled>
      <LangProvider lang={lang}>
        <SetLangCtx.Provider value={setLang}>
          <DemoCtx.Provider value={{ newWeekUploaded, setNewWeekUploaded, passportRevoked, setPassportRevoked, decisions, addDecision }}>
            {children}
          </DemoCtx.Provider>
        </SetLangCtx.Provider>
      </LangProvider>
    </PrivacyProvider>
  );
}
