// /officer/borrowers/[id]/alerts — the live new-week demo moment (tour step 9, Demo Day 5:10–6:10).
import * as React from 'react';
import { Upload, FileCheck2 } from 'lucide-react';
import { formatDate } from '../util';
import { Button } from '../core';
import { AlertCard, Banner, ChangeSummary } from '../feedback';
import { alert, changes } from '../fixtures';
import { Card, ScreenProps, ScreenRoot, Shell } from './shared';

export interface AlertsScreenProps extends ScreenProps { /** Before or after the new week is uploaded. */ uploaded?: boolean }
export function AlertsScreen({ lang, privacy = true, tour = true, height = 860, uploaded: start = true }: AlertsScreenProps) {
  const [uploaded, setUploaded] = React.useState(start);
  const [busy, setBusy] = React.useState(false);
  const upload = () => { setBusy(true); window.setTimeout(() => { setBusy(false); setUploaded(true); }, 900); };
  return (
    <ScreenRoot privacy={privacy} lang={lang}>
      {(l, setL) => (
        <Shell nav="borrower" active="alerts" height={height} lang={l} onLang={setL}
          tour={tour && { step: 9, title: 'Early warning', caption: 'A new week arrives: the lean-week map, affordability and schedule recalculate, and a Bangla alert explains why.' }}>
          <div className="cl-pagehead">
            <div>
              <h1 className="large-title">Alerts</h1>
              <p className="cl-pagehead__sub">Records updated {formatDate('2026-12-04')} · rules run on every upload</p>
            </div>
            <Button variant="filled" icon={Upload} onClick={upload} disabled={busy}>{busy ? 'Reading statement…' : 'Add new week'}</Button>
          </div>
          {busy && <Banner tone="info" icon={FileCheck2} title="Parsing statement_7-13_Dec.pdf">2 pages · 14 rows · 7 Dec – 13 Dec 2026</Banner>}
          {uploaded ? (
            <div className="cl-grid cl-grid--1-1">
              <Card title="New week uploaded" subtitle="2 pages · 14 rows · 7 Dec – 13 Dec 2026 · no balance warnings">
                <ChangeSummary lines={changes} />
              </Card>
              <AlertCard {...alert} />
            </div>
          ) : (
            <Banner tone="neutral" title="No open alerts">Upload the next week of statements to run the checks for falling inflows, new recurring debt and missed instalments.</Banner>
          )}
          <Banner tone="warning" title="Stale records cannot support a current health assessment.">Shown when the last upload is more than 14 days old, e.g. “Records last updated 23 days ago.”</Banner>
        </Shell>
      )}
    </ScreenRoot>
  );
}
