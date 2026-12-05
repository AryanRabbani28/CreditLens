// One live example per component, mounted by components/<Comp>/preview.html. Copy these as usage examples.
import * as React from 'react';
import { Check, Plus, Upload, Inbox, Users, Bell, ScrollText, SlidersHorizontal, Gauge } from 'lucide-react';
import { Button, SegmentedControl, Switch, StatusChip, ProvenanceTag, SyntheticBadge, TextField } from './core';
import { TracedFigure, StatTile, CoverageBar, GroupedList, TransactionTable } from './data';
import { EvidenceDrawer, StatementPageViewer, LedgerPhotoViewer, ReconcileMatch } from './evidence';
import { CashFlowChart, ForecastFan, AffordabilityWaterfall, ScheduleCompare, CalibrationChart } from './charts';
import { Toolbar, Sidebar, TourBar, AppIcon } from './chrome';
import { Banner, AlertCard, ChangeSummary, EmptyState } from './feedback';
import { ShareCard, QRCode } from './passport';
import { Card } from './screens/shared';
import { Masked, PrivacyProvider, usePrivacy } from './util';
import * as F from './fixtures';

const Row = ({ children, col, bg }: { children: React.ReactNode; col?: boolean; bg?: boolean }) => (
  <div className={['cl-demo', col && 'cl-demo--col', bg && 'cl-demo--bg'].filter(Boolean).join(' ')}>{children}</div>
);

export const demos: Record<string, () => JSX.Element> = {
  Button: () => (
    <Row>
      <Button variant="filled" icon={Check}>Approve</Button>
      <Button variant="tinted" icon={Upload}>Add new week</Button>
      <Button variant="gray">Not a duplicate</Button>
      <Button variant="plain">Skip</Button>
      <Button variant="destructive">Decline</Button>
      <Button variant="filled" size="sm" icon={Plus}>Add borrower</Button>
      <Button variant="filled" size="lg">Create link</Button>
      <Button variant="filled" disabled>Submit decision</Button>
    </Row>
  ),
  SegmentedControl: () => (
    <Row col>
      <div><SegmentedControl label="Period" defaultValue="weekly" options={[{ value: 'weekly', label: 'Weekly' }, { value: 'monthly', label: 'Monthly' }]} /></div>
      <div><SegmentedControl size="sm" label="Filter" options={[{ value: 'all', label: 'All' }, { value: 'alerts', label: 'Alerts' }, { value: 'stale', label: 'Stale' }]} /></div>
      <div style={{ maxWidth: 360 }}><SegmentedControl size="lg" block label="Link expiry" defaultValue="7d" options={[{ value: '24h', label: <span className="cl-bn">২৪ ঘণ্টা</span> }, { value: '7d', label: <span className="cl-bn">৭ দিন</span> }, { value: '30d', label: <span className="cl-bn">৩০ দিন</span> }]} /></div>
    </Row>
  ),
  Switch: () => (
    <Row col>
      <Switch label="Show baseline" defaultChecked />
      <Switch label="Privacy mode" />
      <Switch label="Consent recorded" defaultChecked disabled />
    </Row>
  ),
  TextField: () => (
    <Row col>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 220px))', gap: 16 }}>
        <TextField label="Amount" suffix="BDT" inputMode="decimal" placeholder="0" defaultValue="1,500" hint="Bangla digits accepted: ১৫০০" />
        <TextField label="Statement password" type="password" placeholder="Sent once, never stored" />
        <TextField label="Reason (min 10 characters)" defaultValue="Field" error="Write at least 10 characters." />
      </div>
    </Row>
  ),
  StatusChip: () => (
    <Row col>
      <Row><StatusChip status="healthy" /><StatusChip status="watch" /><StatusChip status="alert" /><StatusChip status="stale" detail="23 days" /><StatusChip status="insufficient_evidence" /><StatusChip status="new" /></Row>
      <Row><StatusChip status="healthy" lang="bn" /><StatusChip status="watch" lang="bn" /><StatusChip status="alert" lang="bn" /><StatusChip status="stale" lang="bn" size="sm" /><StatusChip status="insufficient_evidence" lang="bn" size="sm" /></Row>
    </Row>
  ),
  ProvenanceTag: () => (
    <Row col>
      <Row><ProvenanceTag kind="observed" source="bKash statement" /><ProvenanceTag kind="declared" source="ledger" /><ProvenanceTag kind="inferred" source="confirm" /><ProvenanceTag kind="forecast" source="P25" /><ProvenanceTag kind="observed" source="statement" corrected /></Row>
      <Row><ProvenanceTag kind="observed" compact /><ProvenanceTag kind="declared" compact /><ProvenanceTag kind="inferred" compact /><ProvenanceTag kind="forecast" compact /><ProvenanceTag kind="declared" source="কাগজের খাতা" lang="bn" /></Row>
    </Row>
  ),
  SyntheticBadge: () => <Row><SyntheticBadge /><SyntheticBadge variant="mockup" /><SyntheticBadge variant="illustrative" /></Row>,
  Masked: () => {
    const Inner = () => {
      const { enabled, setEnabled } = usePrivacy();
      return (
        <Row col>
          <Switch label="Privacy mode" checked={enabled} onChange={setEnabled} />
          <div className="cl-glist" style={{ maxWidth: 420 }}>
            <GroupedList sections={[{ id: 'm', rows: [
              { id: 'n', title: 'Name', value: <Masked value="Rina Begum" /> },
              { id: 'p', title: 'Phone', value: <Masked value="01000000089" kind="phone" /> },
              { id: 'w', title: 'Wallet', value: <Masked value="AC-00004821" kind="id" /> },
              { id: 't', title: 'Description', value: <Masked value="Send money to 01000000731" kind="text" /> },
            ] }]} />
          </div>
        </Row>
      );
    };
    return <PrivacyProvider defaultEnabled><Inner /></PrivacyProvider>;
  },
  TracedFigure: () => {
    const [n, setN] = React.useState('');
    return (
      <Row col>
        <Row>
          <TracedFigure value={9850} provenance="observed" label="Reconciled weekly income" size="xl" onOpen={() => setN('Reconciled weekly income → statement rows 1, 2, 6 and 5 ledger entries')} />
          <TracedFigure value={5000} provenance="declared" label="Ledger income" size="lg" onOpen={() => setN('Ledger income → photo 1, entries 1–5')} />
          <TracedFigure value={1500} provenance="forecast" label="Recommended maximum instalment" size="lg" active />
          <TracedFigure value={-1500} provenance="observed" label="Confirmed duplicate" signed corrected />
          <TracedFigure value={4} unit="weeks" provenance="observed" label="Lean weeks" />
        </Row>
        <div className="cl-muted cl-foot">{n || 'Click a figure: it opens the evidence drawer in the app.'}</div>
      </Row>
    );
  },
  StatTile: () => (
    <Row bg>
      <div className="cl-grid cl-grid--4" style={{ width: '100%' }}>
        <StatTile label="Reconciled income, last week" figure={<TracedFigure value={9850} provenance="observed" label="Reconciled income" size="xl" />} caption="Statement + ledger" />
        <StatTile label="Average weekly income" figure={<TracedFigure value={13306} provenance="observed" label="Average weekly income" size="xl" />} caption="Volatility 19.4%" />
        <StatTile label="Lean weeks ahead" figure={<TracedFigure value={1} unit="weeks" provenance="forecast" label="Lean weeks ahead" size="xl" />} provenance="forecast" caption="Next 4 weeks" />
        <StatTile tone="tint" label="Recommended max instalment" figure={<TracedFigure value={1500} provenance="forecast" label="Recommended max instalment" size="xl" />} caption="Policy v3" />
      </div>
    </Row>
  ),
  CoverageBar: () => <Row col><CoverageBar {...F.rina.coverage} from={F.rina.dataRange.from} to={F.rina.dataRange.to} weeks={16} /></Row>,
  GroupedList: () => (
    <Row bg col>
      <div style={{ maxWidth: 420 }}>
        <GroupedList sections={[
          { id: 'a', header: 'Assumptions', rows: [
            { id: '1', title: 'Data coverage', value: '62% observed' },
            { id: '2', title: 'Quantile used', subtitle: 'P25 = cautious estimate', value: 'P25' },
            { id: '3', title: 'Lender policy v3', subtitle: 'Applies from 1 Dec', accessory: 'chevron', onClick: () => {} },
          ], footer: 'Estimates, not guarantees. The officer decides.' },
          { id: 'b', header: 'Share', rows: [
            { id: 'i', title: <span className="cl-bn">আয়ের সারাংশ</span>, subtitle: 'Income summary', accessory: 'check', selected: true, onClick: () => {} },
            { id: 'p', title: <span className="cl-bn">পরিচয়ের মূল তথ্য</span>, subtitle: 'Identity basics', accessory: 'check', selected: false, onClick: () => {} },
          ] },
        ]} />
      </div>
    </Row>
  ),
  TransactionTable: () => <PrivacyProvider defaultEnabled><div className="cl-card cl-card--flush" style={{ margin: 16 }}><TransactionTable rows={F.transactions.slice(0, 6)} activeId="t2" /></div></PrivacyProvider>,
  Card: () => (
    <Row bg col>
      <Card title="Weekly cash flow" subtitle="Inflows above the line, outflows below." actions={<SegmentedControl size="sm" label="Period" options={[{ value: 'w', label: 'Weekly' }, { value: 'm', label: 'Monthly' }]} />}>
        <p className="cl-note" style={{ margin: 0 }}>Card body. Cards sit on `bg` with `shadow-card`; titles use title-2.</p>
      </Card>
    </Row>
  ),
  StatementPageViewer: () => <PrivacyProvider defaultEnabled><div style={{ padding: 16, maxWidth: 520 }}><StatementPageViewer page={F.statementPage} highlights={[0, 1, 5]} height={380} /></div></PrivacyProvider>,
  LedgerPhotoViewer: () => {
    const [a, setA] = React.useState('l2');
    return <div style={{ padding: 16, maxWidth: 520 }}><LedgerPhotoViewer entries={F.ledger.entries} activeId={a} onSelect={(e) => setA(e.id)} height={400} /></div>;
  },
  EvidenceDrawer: () => (
    <PrivacyProvider defaultEnabled>
      <div className="cl-demo--bg" style={{ display: 'flex', justifyContent: 'flex-end', padding: 8 }}>
        <EvidenceDrawer inline height={760} label="Digital income · week of 30 Nov" value={6350} provenance="observed" provenanceSource="bKash statement"
          sources={[
            { id: '1', n: 1, kind: 'statement_row', title: 'Cash in · Agent 3391', meta: 'Statement p.1 · row 1 · 30/11/26', amount: 2000 },
            { id: '2', n: 2, kind: 'statement_row', title: 'Merchant payment received', meta: 'Statement p.1 · row 2 · 01/12/26', amount: 1500 },
            { id: '3', n: 3, kind: 'statement_row', title: 'Received from 01000000905', meta: 'Statement p.1 · row 6 · 03/12/26', amount: 2850 },
            { id: 'c', kind: 'correction', title: 'Row 1 recategorised: Cash-in → Business income', meta: 'Officer Tania · 4 Dec 2026' },
          ]}>
          <StatementPageViewer page={F.statementPage} highlights={[0, 1, 5]} height={360} />
        </EvidenceDrawer>
      </div>
    </PrivacyProvider>
  ),
  ReconcileMatch: () => <Row bg col><ReconcileMatch match={F.reconciliation.match} /></Row>,
  CashFlowChart: () => <div style={{ padding: 20 }}><CashFlowChart data={F.weekly} obligations={F.existingInstalment} /></div>,
  ForecastFan: () => <div style={{ padding: 20 }}><ForecastFan history={F.weekly.slice(-10).map((w) => ({ weekStart: w.weekStart, value: w.inflow }))} forecast={F.forecast} showBaseline /></div>,
  AffordabilityWaterfall: () => {
    const [k, setK] = React.useState('recommended');
    return <div style={{ padding: 20 }}><AffordabilityWaterfall steps={F.affordability} activeKey={k} onOpen={(s) => setK(s.key)} /></div>;
  },
  ScheduleCompare: () => <div style={{ padding: 20 }}><ScheduleCompare weeks={F.schedule.weeks} /></div>,
  CalibrationChart: () => <div style={{ padding: 20 }}><CalibrationChart rows={F.calibration.rows} illustrative /></div>,
  Toolbar: () => <PrivacyProvider defaultEnabled><Toolbar inline /></PrivacyProvider>,
  Sidebar: () => {
    const [v, setV] = React.useState('portfolio');
    return (
      <div style={{ height: 360, display: 'flex', background: 'var(--bg)' }}>
        <Sidebar value={v} onChange={setV} sections={[
          { id: 'b', label: 'Branch', items: [{ id: 'portfolio', label: 'Portfolio', icon: Users, badge: 8 }, { id: 'alerts', label: 'Alerts', icon: Bell, badge: 4, badgeTone: 'critical' }, { id: 'log', label: 'Override log', icon: ScrollText }] },
          { id: 's', label: 'Evidence & policy', items: [{ id: 'policy', label: 'Lender policy', icon: SlidersHorizontal }, { id: 'model', label: 'Model card', icon: Gauge }] },
        ]} />
      </div>
    );
  },
  TourBar: () => {
    const [s, setS] = React.useState(4);
    const titles = ['Landing', 'Portfolio', 'Intake', 'Evidence Map', 'Reconciliation', 'Forecast & affordability', 'Schedule', 'Decision', 'Early warning', 'Passport', 'Model card'];
    return <div style={{ position: 'relative', height: 120, background: 'var(--bg)' }}><TourBar inline step={s} total={11} title={titles[s - 1]} caption="Click any figure to see the source row." onBack={() => setS(Math.max(1, s - 1))} onNext={() => setS(Math.min(11, s + 1))} /></div>;
  },
  AppIcon: () => (
    <Row>
      <AppIcon size={64} /><AppIcon size={40} /><AppIcon size={28} />
      <span style={{ color: 'var(--brand)' }}><AppIcon size={32} variant="glyph" /></span>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }}><AppIcon size={28} /><span className="cl-wordmark">CreditLens</span></span>
    </Row>
  ),
  Banner: () => (
    <Row col>
      <Banner tone="warning" title="Records last updated 23 days ago.">Stale records cannot support a current health assessment.</Banner>
      <Banner tone="info" title="Insufficient evidence to estimate repayment capacity.">Missing: no household expense declaration · fewer than 8 weeks of records.</Banner>
      <Banner tone="critical" title="No schedule within lender limits avoids pressure weeks." action={<Button size="sm" variant="gray">Review loan size</Button>}>Consider reviewing loan size or tenor.</Banner>
      <Banner tone="positive" title="Decision recorded">It appears in the override log now.</Banner>
    </Row>
  ),
  AlertCard: () => <Row bg col><div style={{ maxWidth: 560 }}><AlertCard {...F.alert} /></div></Row>,
  ChangeSummary: () => <Row col><ChangeSummary lines={F.changes} uploadedAt="2026-12-13" /></Row>,
  EmptyState: () => <EmptyState icon={Inbox} title="No overrides yet" action={<Button variant="tinted">Open portfolio</Button>}>The override log records every time an officer changes or declines a recommendation, with the reason.</EmptyState>,
  ShareCard: () => (
    <Row bg>
      <div style={{ width: 340 }}><ShareCard url={F.passport.url} fields={F.passport.fieldsBn} expiresAt={F.passport.expiresAt} views={3} lang="bn" qrSize={180} /></div>
      <div style={{ width: 340 }}><ShareCard url={F.passport.url} fields={F.passport.fields} expiresAt={F.passport.expiresAt} views={3} state="revoked" qrSize={180} /></div>
    </Row>
  ),
  QRCode: () => <Row><div className="cl-share__qr"><QRCode value={F.passport.url} size={220} /></div><span className="cl-muted cl-foot">Scannable · keep ≥ 250 px on a projector, with the short link printed below.</span></Row>,
};
