'use client';
import { Toolbar } from '@/components/creditlens/chrome';
import { SyntheticBadge } from '@/components/creditlens/core';
import { CalibrationChart } from '@/components/creditlens/charts';
import { Banner } from '@/components/creditlens/feedback';
import { calibration } from '@/components/creditlens/fixtures';
import { useLang, T } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { useSetLang } from '@/components/app/Providers';
import { ModeSwitch } from '@/components/app/OfficerShell';
import { modelCard } from '@/lib/mock';

const PENDING = <span className="cl-muted">Evaluation pending</span>;

export default function ModelCard() {
  const lang = useLang();
  const setLang = useSetLang();
  return (
    <>
      <Toolbar synthetic="mockup" lang={lang} onLangChange={setLang} title={<ModeSwitch />} />
      <main className="app-page">
        <div className="cl-pagehead">
          <div>
            <h1 className="large-title"><T>Model card</T></h1>
            <p className="cl-pagehead__sub">How the forecast is built and checked</p>
          </div>
          <SyntheticBadge variant="illustrative" />
        </div>
        <Banner tone="warning" title="Illustrative — evaluation runs Dec 19–20">No result on this page is a real measurement. Evaluation figures appear after the held-out test.</Banner>

        <Card title="What we forecast">
          <p className="app-note">Weekly net cash inflow for 1–12 weeks ahead. Weeks 13–52 appear only as illustrative scenarios.</p>
        </Card>

        <Card title="Data" actions={<SyntheticBadge variant="synthetic" />}>
          <ul className="app-list">
            <li>Synthetic borrowers only: 8 seeded in this mockup, up to 16 weeks of records each.</li>
            <li>Share of real data: none.</li>
            <li>Held-out weeks: chosen at evaluation. {PENDING}</li>
          </ul>
        </Card>

        <Card title="Models compared">
          <ul className="app-list">
            {modelCard.models.map((m) => <li key={m.id}><b>{m.kind}:</b> {m.name}</li>)}
          </ul>
        </Card>

        <Card pad={false} title="Accuracy" subtitle="Error by horizon bucket, lower is better.">
          <div className="cl-table-wrap">
            <table className="cl-table">
              <thead><tr><th scope="col">Model</th><th scope="col">Weeks 1–4</th><th scope="col">Weeks 5–12</th></tr></thead>
              <tbody>
                {modelCard.models.map((m) => <tr key={m.id}><th scope="row">{m.name}</th><td>{PENDING}</td><td>{PENDING}</td></tr>)}
              </tbody>
            </table>
          </div>
        </Card>

        <Card title="Calibration" subtitle="Observed coverage against target for each quantile. Illustrative values.">
          <CalibrationChart rows={calibration.rows} illustrative />
        </Card>

        <Card title="Known limits">
          <ul className="app-list">{modelCard.limits.map((l) => <li key={l}>{l}</li>)}</ul>
        </Card>

        <Card title="Last evaluated">
          <p className="app-note">Pending — evaluation runs Dec 19–20.</p>
        </Card>
      </main>
    </>
  );
}
