// Bundle entry: assigns window.CreditLens. Build: esbuild (iife, classic JSX, react aliased to window.React).
import { Button, SegmentedControl, Switch, StatusChip, ProvenanceTag, SyntheticBadge, TextField } from './core';
import { TracedFigure, StatTile, CoverageBar, GroupedList, TransactionTable } from './data';
import { EvidenceDrawer, StatementPageViewer, LedgerPhotoViewer, ReconcileMatch, SyntheticStatement, LedgerPlaceholder } from './evidence';
import { CashFlowChart, ForecastFan, AffordabilityWaterfall, ScheduleCompare, CalibrationChart, ChartLegend } from './charts';
import { Toolbar, Sidebar, TourBar, AppIcon } from './chrome';
import { Banner, AlertCard, ChangeSummary, EmptyState } from './feedback';
import { ShareCard, QRCode } from './passport';
import { Card } from './screens/shared';
import { PortfolioScreen } from './screens/PortfolioScreen';
import { EvidenceMapScreen } from './screens/EvidenceMapScreen';
import { AssessmentScreen } from './screens/AssessmentScreen';
import { AlertsScreen } from './screens/AlertsScreen';
import { PassportScreen } from './screens/PassportScreen';
import * as fixtures from './fixtures';
import { demos } from './demos';
import { Masked, PrivacyProvider, usePrivacy, LangProvider, useLang, formatBDT, formatDate, formatNumber, maskName, maskPhone, maskId, maskText } from './util';

const api = {
  Button, SegmentedControl, Switch, StatusChip, ProvenanceTag, SyntheticBadge, TextField,
  TracedFigure, StatTile, CoverageBar, GroupedList, TransactionTable,
  EvidenceDrawer, StatementPageViewer, LedgerPhotoViewer, ReconcileMatch,
  CashFlowChart, ForecastFan, AffordabilityWaterfall, ScheduleCompare, CalibrationChart,
  Toolbar, Sidebar, TourBar, AppIcon, Card,
  Banner, AlertCard, ChangeSummary, EmptyState,
  ShareCard, QRCode, Masked,
  // providers and helpers (not cards)
  PrivacyProvider, usePrivacy, LangProvider, useLang, ChartLegend, SyntheticStatement, LedgerPlaceholder,
  format: { formatBDT, formatDate, formatNumber },
  mask: { maskName, maskPhone, maskId, maskText },
  fixtures,
  demos,
  screens: { PortfolioScreen, EvidenceMapScreen, AssessmentScreen, AlertsScreen, PassportScreen },
};
const w = window as any;
w.CreditLens = Object.assign(w.CreditLens || {}, api);
