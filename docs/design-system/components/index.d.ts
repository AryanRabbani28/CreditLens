// CreditLens component types — documentation for consumers (window.CreditLens or a port into frontend/components).
// Props are read from <Comp>Props. Sources: project/components/src/*.tsx.
import type * as React from 'react';
import type { LucideIcon } from 'lucide-react';

// ---------- util ----------
export type Lang = 'en' | 'bn';
export type Provenance = 'observed' | 'declared' | 'inferred' | 'forecast';
export declare const cx: (...a: Array<string | false | null | undefined | 0>) => string;
/** 12000 -> "12,000" (en-IN lakh grouping: 18,00,000) or "১২,০০০" (bn-BD). */
export declare function formatNumber(n: number, lang?: Lang): string;
/** One formatter for money. Uses a true minus sign (−) for negatives. */
export declare function formatBDT(n: number, opts?: {
    lang?: Lang;
    sign?: boolean;
    unit?: boolean;
}): string;
/** "14 Dec 2026" / "14 Dec" (short). Dates are ISO yyyy-mm-dd, read as local dates. */
export declare function formatDate(iso: string, opts?: {
    lang?: Lang;
    short?: boolean;
}): string;
export declare const weekOf: (iso: string, lang?: Lang) => string;
export declare const maskName: (s: string) => string;
export declare const maskPhone: (s: string) => string;
export declare const maskId: (s: string) => string;
export declare const maskText: (s: string) => string;
export type MaskKind = 'name' | 'phone' | 'id' | 'text';
export declare const mask: (value: string, kind: MaskKind) => string;
type PrivacyState = {
    enabled: boolean;
    setEnabled: (v: boolean) => void;
};
export interface PrivacyProviderProps {
    /** Uncontrolled starting value. Demo Day default: true. */
    defaultEnabled?: boolean;
    enabled?: boolean;
    onChange?: (v: boolean) => void;
    children?: React.ReactNode;
}
export declare function PrivacyProvider({ defaultEnabled, enabled, onChange, children }: PrivacyProviderProps): React.JSX.Element;
export declare const usePrivacy: () => PrivacyState;
export interface MaskedProps {
    value: string;
    kind?: MaskKind;
    /** Force masking regardless of context (printable views, public Passport). */
    force?: boolean;
    className?: string;
}
/** Renders `value`, masked when privacy mode is on. */
export declare function Masked({ value, kind, force, className }: MaskedProps): React.JSX.Element;
export declare const LangProvider: ({ lang, children }: {
    lang: Lang;
    children?: React.ReactNode;
}) => React.JSX.Element;
export declare const useLang: () => Lang;
/** Width of an element, tracked with ResizeObserver (charts lay out to it). */
export declare function useWidth<T extends HTMLElement>(fallback?: number): [React.RefObject<T>, number];
/** Nice axis ticks: 0, 2,000, 4,000 … */
export declare function niceTicks(max: number, count?: number): number[];
export declare const compact: (n: number) => string;
/** A bar with a 4px rounded data end and a square baseline end. */
export declare function barPath(x: number, w: number, y0: number, y1: number, r?: number): string;
/** Horizontal bar: square at x0, rounded at x1. */
export declare function hbarPath(x0: number, x1: number, y: number, h: number, r?: number): string;
// ---------- fixtures ----------
export type BorrowerStatus = 'healthy' | 'watch' | 'alert' | 'stale' | 'insufficient_evidence' | 'new';
export interface BorrowerSummary {
    id: string;
    name: string;
    occupation: string;
    area: string;
    status: BorrowerStatus;
    lastUpdated: string;
    daysSinceUpdate: number;
    openAlerts: number;
    nextInstalment?: {
        date: string;
        amount: number;
    };
    leanWeeksNext4: number;
    synthetic: true;
}
export declare const borrowers: BorrowerSummary[];
export declare const rina: {
    id: string;
    name: string;
    occupation: string;
    area: string;
    phone: string;
    wallet: string;
    status: BorrowerStatus;
    lastUpdated: string;
    dataRange: {
        from: string;
        to: string;
    };
    weeksOfRecords: number;
    coverage: {
        observed: number;
        declared: number;
        unknown: number;
    };
};
export interface WeeklyPoint {
    weekStart: string;
    inflow: number;
    outflow: number;
    lean: boolean;
}
export declare const weekly: WeeklyPoint[];
export declare const existingInstalment = 1500;
export declare const summary: {
    avgWeeklyIncome: number;
    volatility: number;
    leanWeeks: number;
    obligations: number;
    reconciledLastWeek: number;
};
export interface ForecastPoint {
    weekStart: string;
    horizon: number;
    p25: number;
    p50: number;
    p75: number;
    baseline: number;
}
export declare const forecast: ForecastPoint[];
export type WaterfallKind = 'start' | 'minus' | 'subtotal' | 'cap' | 'result';
export interface WaterfallStep {
    key: string;
    label: string;
    labelBn: string;
    value: number;
    kind: WaterfallKind;
    provenance: Provenance;
    note?: string;
}
export declare const affordability: WaterfallStep[];
export interface ScheduleWeek {
    weekStart: string;
    rigid: number;
    fitted: number;
    capacityP25: number;
}
export declare const schedule: {
    weeks: ScheduleWeek[];
    rigid: {
        principal: number;
        serviceCharge: number;
        totalRepayment: number;
        maturity: string;
        pressureWeeks: number;
    };
    fitted: {
        principal: number;
        serviceCharge: number;
        totalRepayment: number;
        maturity: string;
        pressureWeeks: number;
    };
    constraints: string[];
};
export interface Txn {
    id: string;
    date: string;
    description: string;
    amount: number;
    direction: 'in' | 'out';
    category: string;
    confidence: number;
    reason: string;
    provenance: Provenance;
    row: number;
    flags: Array<'possible_lender_payment' | 'balance_inconsistency' | 'possible_duplicate'>;
    correction?: {
        from: string;
        to: string;
        by: string;
        at: string;
    };
}
export declare const transactions: Txn[];
export interface StatementRow {
    date: string;
    trx: string;
    desc: string;
    pii?: string;
    debit?: number;
    credit?: number;
    balance: number;
    bbox: [number, number, number, number];
}
export declare const statementPage: {
    documentId: string;
    page: number;
    widthPt: number;
    heightPt: number;
    holder: string;
    wallet: string;
    period: string;
    opening: number;
    rows: StatementRow[];
    piiBoxes: [number, number, number, number][];
};
export interface LedgerEntry {
    id: string;
    n: number;
    date: string;
    amount: number;
    type: 'income' | 'expense' | 'credit_given' | 'repayment_received';
    note: string;
    marker: {
        x: number;
        y: number;
    };
}
export declare const ledger: {
    photo: {
        id: string;
        width: number;
        height: number;
        takenAt: string;
    };
    entries: LedgerEntry[];
};
export declare const reconciliation: {
    match: {
        id: string;
        score: number;
        digital: {
            date: string;
            amount: number;
            direction: string;
            desc: string;
            row: number;
        };
        ledger: {
            date: string;
            amount: number;
            type: string;
            note: string;
            entry: number;
        };
        reasons: string[];
    };
    summary: {
        key: string;
        label: string;
        value: number;
    }[];
};
export declare const calibration: {
    illustrative: boolean;
    rows: {
        quantile: string;
        target: number;
        observed: number;
    }[];
};
export declare const alert: {
    id: string;
    type: string;
    triggeredAt: string;
    titleBn: string;
    titleEn: string;
    bn: string;
    en: string;
    rule: string;
    facts: string[];
    cached: boolean;
};
export declare const changes: readonly [{
    readonly area: "Lean-week map";
    readonly before: "No lean week in next 4";
    readonly after: "Week of 14 Dec projected lean (P50 −22%)";
    readonly tone: "warning";
}, {
    readonly area: "Affordability";
    readonly before: "BDT 1,500";
    readonly after: "BDT 1,100";
    readonly tone: "critical";
}, {
    readonly area: "Schedule";
    readonly before: "1 pressure week";
    readonly after: "2 pressure weeks";
    readonly tone: "critical";
}, {
    readonly area: "Detected";
    readonly before: "—";
    readonly after: "New recurring outflow BDT 700 weekly (inferred, confirm)";
    readonly tone: "info";
}];
export declare const passport: {
    token: string;
    url: string;
    createdAt: string;
    expiresAt: string;
    fields: string[];
    fieldsBn: string[];
    views: number;
    accessLog: {
        at: string;
        viewer: string;
    }[];
};
// ---------- core ----------
export declare const ICON: {
    readonly size: 16;
    readonly strokeWidth: 1.75;
};
export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
    /** filled = the one primary action per view; tinted = secondary emphasis; gray = neutral; plain = text-only; destructive = Decline / Revoke. */
    variant?: 'filled' | 'tinted' | 'gray' | 'plain' | 'destructive';
    size?: 'sm' | 'md' | 'lg';
    /** A lucide-react icon component, drawn before the label. */
    icon?: LucideIcon;
    iconAfter?: LucideIcon;
    block?: boolean;
}
export declare function Button({ variant, size, icon: Icon, iconAfter: After, block, className, children, type, ...rest }: ButtonProps): React.JSX.Element;
export interface SegmentOption<V extends string = string> {
    value: V;
    label: React.ReactNode;
    icon?: LucideIcon;
}
export interface SegmentedControlProps<V extends string = string> {
    options: SegmentOption<V>[];
    value?: V;
    defaultValue?: V;
    onChange?: (v: V) => void;
    size?: 'sm' | 'md' | 'lg';
    /** Accessible name for the group, e.g. "Chart period". */
    label: string;
    block?: boolean;
}
export declare function SegmentedControl<V extends string = string>({ options, value, defaultValue, onChange, size, label, block }: SegmentedControlProps<V>): React.JSX.Element;
export interface SwitchProps {
    checked?: boolean;
    defaultChecked?: boolean;
    onChange?: (v: boolean) => void;
    /** Visible label (required for accessibility; hide visually with labelHidden). */
    label: React.ReactNode;
    labelHidden?: boolean;
    disabled?: boolean;
}
export declare function Switch({ checked, defaultChecked, onChange, label, labelHidden, disabled }: SwitchProps): React.JSX.Element;
export interface StatusChipProps {
    status: BorrowerStatus;
    lang?: Lang;
    /** e.g. "23 days" shown after the label for stale records. */
    detail?: string;
    size?: 'sm' | 'md';
}
/** Portfolio health status. Never a score, grade, probability or risk level. */
export declare function StatusChip({ status, lang, detail, size }: StatusChipProps): React.JSX.Element;
export interface ProvenanceTagProps {
    kind: Provenance;
    /** Where it came from: "bKash statement", "ledger", "borrower", "P25". */
    source?: string;
    corrected?: boolean;
    lang?: Lang;
    /** Icon only (still has an accessible label). */
    compact?: boolean;
}
/** Observed / declared / inferred / forecast, told apart by fill style, icon and word, never by colour alone. */
export declare function ProvenanceTag({ kind, source, corrected, lang, compact }: ProvenanceTagProps): React.JSX.Element;
export interface SyntheticBadgeProps {
    /** synthetic = "Synthetic demo data" (global chrome); mockup = Round 1 label; illustrative = model card before evaluation. */
    variant?: 'synthetic' | 'mockup' | 'illustrative';
}
export declare function SyntheticBadge({ variant }: SyntheticBadgeProps): React.JSX.Element;
export interface TextFieldProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'size'> {
    label: React.ReactNode;
    hint?: React.ReactNode;
    error?: React.ReactNode;
    /** Unit shown inside the field's trailing edge, e.g. "BDT". */
    suffix?: React.ReactNode;
    size?: 'md' | 'lg';
}
export declare function TextField({ label, hint, error, suffix, size, id, className, ...rest }: TextFieldProps): React.JSX.Element;
// ---------- data ----------
export interface TracedFigureProps {
    value: number;
    unit?: 'BDT' | 'weeks' | 'percent' | 'count';
    provenance: Provenance;
    /** What the number is, read by screen readers and shown in the drawer: "Reconciled weekly income". */
    label: string;
    /** Opens the evidence drawer. Every data figure must have one. */
    onOpen?: () => void;
    size?: 'sm' | 'md' | 'lg' | 'xl';
    lang?: Lang;
    signed?: boolean;
    corrected?: boolean;
    /** Marks the figure that the drawer is currently showing. */
    active?: boolean;
}
/** Every number that comes from data renders through this: value + provenance glyph + underline; click opens its evidence. */
export declare function TracedFigure({ value, unit, provenance, label, onOpen, size, lang, signed, corrected, active }: TracedFigureProps): React.JSX.Element;
export interface StatTileProps {
    label: string;
    /** Usually a <TracedFigure size="xl" />. */
    figure: React.ReactNode;
    caption?: React.ReactNode;
    provenance?: Provenance;
    tone?: 'default' | 'tint';
}
export declare function StatTile({ label, figure, caption, provenance, tone }: StatTileProps): React.JSX.Element;
export interface CoverageBarProps {
    observed: number;
    declared: number;
    unknown: number;
    from: string;
    to: string;
    weeks: number;
    lang?: Lang;
}
/** Share of weekly income that is observed / declared / unknown: a thin segmented bar with its legend. */
export declare function CoverageBar({ observed, declared, unknown, from, to, weeks, lang }: CoverageBarProps): React.JSX.Element;
export interface ListRow {
    id: string;
    title: React.ReactNode;
    subtitle?: React.ReactNode;
    /** Leading element: an icon, avatar or checkbox. */
    leading?: React.ReactNode;
    /** Trailing value or element. */
    value?: React.ReactNode;
    accessory?: 'chevron' | 'check' | 'none';
    selected?: boolean;
    onClick?: () => void;
}
export interface ListSection {
    id: string;
    header?: React.ReactNode;
    footer?: React.ReactNode;
    rows: ListRow[];
}
export interface GroupedListProps {
    sections: ListSection[]; /** Inset (cards) or plain (edge to edge inside a card). */
    variant?: 'inset' | 'plain';
}
/** Apple inset grouped list. Use for settings, assumptions, field pickers, access logs, sidebar-free navigation on phones. */
export declare function GroupedList({ sections, variant }: GroupedListProps): React.JSX.Element;
export interface TransactionTableProps {
    rows: Txn[];
    /** Called with the transaction when its row or amount is activated (opens the drawer on its statement row). */
    onOpen?: (t: Txn) => void;
    activeId?: string;
    lang?: Lang;
}
export declare function TransactionTable({ rows, onOpen, activeId, lang }: TransactionTableProps): React.JSX.Element;
// ---------- evidence ----------
export interface StatementPageData {
    documentId: string;
    page: number;
    widthPt: number;
    heightPt: number;
    holder: string;
    wallet: string;
    period: string;
    opening: number;
    rows: StatementRow[];
    piiBoxes: [number, number, number, number][];
}
export interface StatementPageViewerProps {
    page: StatementPageData;
    /** Row indexes to box, numbered 1, 2, 3 in this order (matches the drawer's source list). */
    highlights: number[];
    /** Height of the scrollable stage in px. */
    height?: number;
    /** Server-rendered page image. When absent the synthetic page is drawn from `page.rows`. */
    imageUrl?: string;
}
/** A statement page with the contributing rows boxed. Boxes are positioned in percentages of the page, so they stay aligned at any zoom. */
export declare function StatementPageViewer({ page, highlights, height, imageUrl }: StatementPageViewerProps): React.JSX.Element;
/** Draws the synthetic statement in PDF points so the row boxes line up exactly. Always labelled synthetic. */
export declare function SyntheticStatement({ page }: {
    page: StatementPageData;
}): React.JSX.Element;
export interface LedgerPhotoViewerProps {
    entries: LedgerEntry[];
    activeId?: string;
    onSelect?: (e: LedgerEntry) => void;
    /** The team's real photo. When absent, a drawn placeholder is shown and labelled AI-generated. */
    photoUrl?: string;
    height?: number;
    lang?: Lang;
}
/** The halkhata photo with numbered markers at normalised (0–1) coordinates. Entries stay Declared. */
export declare function LedgerPhotoViewer({ entries, activeId, onSelect, photoUrl, height, lang }: LedgerPhotoViewerProps): React.JSX.Element;
/** Drawn stand-in for a photographed halkhata page (no real ledger). */
export declare function LedgerPlaceholder({ entries }: {
    entries: LedgerEntry[];
}): React.JSX.Element;
export type EvidenceSourceKind = 'statement_row' | 'ledger_entry' | 'declaration' | 'model' | 'correction';
export interface EvidenceSource {
    id: string;
    kind: EvidenceSourceKind;
    title: string;
    meta: string;
    amount?: number;
    n?: number;
}
export interface EvidenceDrawerProps {
    open?: boolean;
    onClose?: () => void;
    label: string;
    value: number;
    provenance: Provenance;
    provenanceSource?: string;
    sources: EvidenceSource[];
    /** The viewer for the selected source (StatementPageViewer or LedgerPhotoViewer). */
    children?: React.ReactNode;
    /** Render in the document flow (previews, the static mockup's split view) instead of as a fixed side sheet. */
    inline?: boolean;
    height?: number;
}
/** Side sheet listing every source behind a figure, grouped by kind, with the viewer for the selected one. */
export declare function EvidenceDrawer({ open, onClose, label, value, provenance, provenanceSource, sources, children, inline, height }: EvidenceDrawerProps): React.JSX.Element | null;
export interface ReconcileMatchProps {
    match: {
        id: string;
        score: number;
        reasons: string[];
        digital: {
            date: string;
            amount: number;
            desc: string;
            row: number;
        };
        ledger: {
            date: string;
            amount: number;
            note: string;
            entry: number;
        };
    };
    state?: 'pending' | 'confirmed' | 'rejected' | 'skipped';
    onDecide?: (s: 'confirmed' | 'rejected' | 'skipped') => void;
    onUndo?: () => void;
    onOpenRow?: () => void;
    onOpenPhoto?: () => void;
}
/** One candidate match between a ledger entry and a digital record. Nothing is auto-merged: the officer decides. */
export declare function ReconcileMatch({ match, state, onDecide, onUndo, onOpenRow, onOpenPhoto }: ReconcileMatchProps): React.JSX.Element;
export { mask };
// ---------- charts ----------
export interface LegendItem {
    key: string;
    label: React.ReactNode;
    mark: 'bar-in' | 'bar-out' | 'line' | 'line-in' | 'line-dash' | 'line-muted' | 'band' | 'lean' | 'pressure' | 'dot' | 'hatch';
}
export declare function ChartLegend({ items }: {
    items: LegendItem[];
}): React.JSX.Element;
export interface CashFlowPoint {
    weekStart: string;
    inflow: number;
    outflow: number;
    lean: boolean;
    label?: string;
}
export interface CashFlowChartProps {
    data: CashFlowPoint[];
    /** Existing weekly instalment, drawn as a line inside the outflow side. */
    obligations?: number;
    height?: number;
    lang?: Lang;
    onSelect?: (p: CashFlowPoint, i: number) => void;
    selectedIndex?: number;
}
/** Weekly inflows (up) and outflows (down) from one zero baseline, lean weeks shaded. */
export declare function CashFlowChart({ data, obligations, height, lang, onSelect, selectedIndex }: CashFlowChartProps): React.JSX.Element;
export interface ForecastFanProps {
    history: {
        weekStart: string;
        value: number;
    }[];
    forecast: ForecastPoint[];
    showBaseline?: boolean;
    height?: number;
    lang?: Lang;
}
/** Observed income, then a P25–P75 band with the P50 line; horizon zones say how far to trust each week. */
export declare function ForecastFan({ history, forecast, showBaseline, height, lang }: ForecastFanProps): React.JSX.Element;
export interface AffordabilityWaterfallProps {
    steps: WaterfallStep[];
    onOpen?: (s: WaterfallStep) => void;
    activeKey?: string;
    lang?: Lang;
}
/** From conservative income down to the recommended maximum instalment. Every value is a TracedFigure. */
export declare function AffordabilityWaterfall({ steps, onOpen, activeKey, lang }: AffordabilityWaterfallProps): React.JSX.Element;
export interface ScheduleCompareProps {
    weeks: ScheduleWeek[];
    show?: 'both' | 'rigid' | 'fitted';
    height?: number;
    lang?: Lang;
}
/** Rigid vs fitted instalments per week against the P25 capacity line; weeks above capacity are repayment-pressure weeks. */
export declare function ScheduleCompare({ weeks, show, height, lang }: ScheduleCompareProps): React.JSX.Element;
export interface CalibrationChartProps {
    rows: {
        quantile: string;
        target: number;
        observed: number;
    }[];
    /** True until the Dec 19–20 evaluation: dots are drawn hollow and the values are labelled illustrative. */
    illustrative?: boolean;
}
/** For each quantile: target coverage (tick) vs observed coverage on held-out weeks (dot). */
export declare function CalibrationChart({ rows, illustrative }: CalibrationChartProps): React.JSX.Element;
export { ProvenanceTag };
// ---------- chrome ----------
export interface AppIconProps {
    size?: number; /** 'icon' = squircle tile; 'glyph' = the lens mark alone in currentColor. */
    variant?: 'icon' | 'glyph';
}
/** Proposed CreditLens mark: a lens over a rising bar. Uses tokens, so it follows the theme. */
export declare function AppIcon({ size, variant }: AppIconProps): React.JSX.Element;
export interface ToolbarProps {
    branch?: string;
    /** Centre title, e.g. the borrower name on profile pages. */
    title?: React.ReactNode;
    lang?: Lang;
    onLangChange?: (l: Lang) => void;
    /** Officer initials for the avatar. */
    officer?: string;
    synthetic?: boolean | 'mockup';
    /** Inline (position: relative) for previews; sticky in the app. */
    inline?: boolean;
}
/** The glass top bar: logo, branch, language, privacy mode and the synthetic-data badge. */
export declare function Toolbar({ branch, title, lang, onLangChange, officer, synthetic, inline }: ToolbarProps): React.JSX.Element;
export interface SidebarItem {
    id: string;
    label: React.ReactNode;
    icon?: LucideIcon;
    badge?: number | string;
    badgeTone?: 'critical' | 'neutral';
    disabled?: boolean;
}
export interface SidebarSection {
    id: string;
    label?: string;
    items: SidebarItem[];
}
export interface SidebarProps {
    sections: SidebarSection[];
    value?: string;
    onChange?: (id: string) => void;
    /** A header block above the sections (e.g. the borrower card on profile pages). */
    header?: React.ReactNode;
    footer?: React.ReactNode;
}
/** macOS-style source list on glass. Borrower profile tabs live here at 1280px+, and become a segmented tab strip below 768px. */
export declare function Sidebar({ sections, value, onChange, header, footer }: SidebarProps): React.JSX.Element;
export interface TourBarProps {
    step: number;
    total: number;
    title: string;
    /** One sentence: what to notice on this screen. */
    caption: string;
    onBack?: () => void;
    onNext?: () => void;
    inline?: boolean;
}
/** Round 1 guided tour: a floating glass capsule so an unaccompanied judge can follow the flow. */
export declare function TourBar({ step, total, title, caption, onBack, onNext, inline }: TourBarProps): React.JSX.Element;
// ---------- feedback ----------
export interface BannerProps {
    tone?: 'info' | 'warning' | 'critical' | 'positive' | 'neutral';
    title: React.ReactNode;
    children?: React.ReactNode;
    action?: React.ReactNode;
    icon?: LucideIcon;
}
/** Inline status message inside a page: stale records, insufficient evidence, no feasible schedule, saved. */
export declare function Banner({ tone, title, children, action, icon }: BannerProps): React.JSX.Element;
export interface AlertCardProps {
    titleBn: string;
    titleEn: string;
    /** LLM-rephrased explanation (from the backend; the frontend never generates text). */
    bn: string;
    en?: string;
    rule: string;
    facts: string[];
    triggeredAt: string;
    cached?: boolean;
    onViewSource?: () => void;
    /** Show English under the Bangla. */
    showEnglish?: boolean;
}
/** An early-warning alert in Bangla, with the rule that fired and the structured facts the text was built from. */
export declare function AlertCard({ titleBn, titleEn, bn, en, rule, facts, triggeredAt, cached, onViewSource, showEnglish }: AlertCardProps): React.JSX.Element;
export interface ChangeLine {
    area: string;
    before: string;
    after: string;
    tone: 'warning' | 'critical' | 'info' | 'positive';
}
export interface ChangeSummaryProps {
    title?: string;
    lines: readonly ChangeLine[];
    uploadedAt?: string;
    onOpenLine?: (l: ChangeLine) => void;
}
/** "What changed" after a new week is uploaded: before → after for each recalculated area. */
export declare function ChangeSummary({ title, lines, uploadedAt, onOpenLine }: ChangeSummaryProps): React.JSX.Element;
export interface EmptyStateProps {
    icon?: LucideIcon;
    title: React.ReactNode;
    children?: React.ReactNode;
    action?: React.ReactNode;
}
export declare function EmptyState({ icon: I, title, children, action }: EmptyStateProps): React.JSX.Element;
// ---------- passport ----------
export interface QRCodeProps {
    value: string;
    size?: number; /** Accessible label. */
    label?: string;
}
/** A real, scannable QR code (qrcode-generator, error level M). The app uses qrcode.react with the same size rules. */
export declare function QRCode({ value, size, label }: QRCodeProps): React.JSX.Element;
export interface ShareCardProps {
    url: string;
    fields: string[];
    expiresAt: string;
    views: number;
    state?: 'active' | 'revoked' | 'expired';
    onCopy?: () => void;
    onPrint?: () => void;
    onRevoke?: () => void;
    lang?: Lang;
    qrSize?: number;
}
/** A live Passport share: large QR, short link, what is shared, expiry, views and Revoke. */
export declare function ShareCard({ url, fields, expiresAt, views, state, onCopy, onPrint, onRevoke, lang, qrSize }: ShareCardProps): React.JSX.Element;
// ---------- screens/shared ----------
export declare const officerNav: {
    id: string;
    label: string;
    items: ({
        id: string;
        label: string;
        icon: React.ForwardRefExoticComponent<Omit<import("lucide-react").LucideProps, "ref"> & React.RefAttributes<SVGSVGElement>>;
        badge: number;
        badgeTone?: undefined;
    } | {
        id: string;
        label: string;
        icon: React.ForwardRefExoticComponent<Omit<import("lucide-react").LucideProps, "ref"> & React.RefAttributes<SVGSVGElement>>;
        badge: number;
        badgeTone: "critical";
    } | {
        id: string;
        label: string;
        icon: React.ForwardRefExoticComponent<Omit<import("lucide-react").LucideProps, "ref"> & React.RefAttributes<SVGSVGElement>>;
        badge?: undefined;
        badgeTone?: undefined;
    })[];
}[];
export declare const borrowerNav: {
    id: string;
    items: ({
        id: string;
        label: string;
        icon: React.ForwardRefExoticComponent<Omit<import("lucide-react").LucideProps, "ref"> & React.RefAttributes<SVGSVGElement>>;
        badge?: undefined;
        badgeTone?: undefined;
    } | {
        id: string;
        label: string;
        icon: React.ForwardRefExoticComponent<Omit<import("lucide-react").LucideProps, "ref"> & React.RefAttributes<SVGSVGElement>>;
        badge: number;
        badgeTone?: undefined;
    } | {
        id: string;
        label: string;
        icon: React.ForwardRefExoticComponent<Omit<import("lucide-react").LucideProps, "ref"> & React.RefAttributes<SVGSVGElement>>;
        badge: number;
        badgeTone: "critical";
    })[];
}[];
export declare function BorrowerHeader(): React.JSX.Element;
export interface ShellProps {
    nav: 'officer' | 'borrower';
    active: string;
    height?: number;
    tour?: {
        step: number;
        title: string;
        caption: string;
    } | false;
    drawer?: React.ReactNode;
    children: React.ReactNode;
    lang: Lang;
    onLang: (l: Lang) => void;
}
export declare function Shell({ nav, active, height, tour, drawer, children, lang, onLang }: ShellProps): React.JSX.Element;
export interface ScreenProps {
    /** Starting language; the toolbar toggle switches it. */
    lang?: Lang;
    /** Privacy mode on at start (Demo Day default). */
    privacy?: boolean;
    /** Show the Round 1 guided-tour bar. */
    tour?: boolean;
    height?: number;
}
export declare function ScreenRoot({ privacy, lang, children }: {
    privacy?: boolean;
    lang?: Lang;
    children: (l: Lang, set: (l: Lang) => void) => React.ReactNode;
}): React.JSX.Element;
export declare function Card({ title, subtitle, actions, children, className, pad }: {
    title?: React.ReactNode;
    subtitle?: React.ReactNode;
    actions?: React.ReactNode;
    children: React.ReactNode;
    className?: string;
    pad?: boolean;
}): React.JSX.Element;
// ---------- screens/PortfolioScreen ----------
export declare function PortfolioScreen({ lang, privacy, tour, height }: ScreenProps): React.JSX.Element;
// ---------- screens/EvidenceMapScreen ----------
export declare function EvidenceMapScreen({ lang, privacy, tour, height }: ScreenProps): React.JSX.Element;
// ---------- screens/AssessmentScreen ----------
export interface AssessmentScreenProps extends ScreenProps {
    /** Show the insufficient-evidence state instead of the waterfall. */
    insufficient?: boolean;
}
export declare function AssessmentScreen({ lang, privacy, tour, height, insufficient }: AssessmentScreenProps): React.JSX.Element;
// ---------- screens/AlertsScreen ----------
export interface AlertsScreenProps extends ScreenProps {
    uploaded?: boolean;
}
export declare function AlertsScreen({ lang, privacy, tour, height, uploaded: start }: AlertsScreenProps): React.JSX.Element;
// ---------- screens/PassportScreen ----------
export interface PassportScreenProps {
    publicState?: 'valid' | 'revoked' | 'expired' | 'invalid';
}
export declare function PassportScreen({ publicState }: PassportScreenProps): React.JSX.Element;

declare global {
  interface Window {
    CreditLens: {
      Button: typeof Button; SegmentedControl: typeof SegmentedControl; Switch: typeof Switch; StatusChip: typeof StatusChip;
      ProvenanceTag: typeof ProvenanceTag; SyntheticBadge: typeof SyntheticBadge; TextField: typeof TextField;
      TracedFigure: typeof TracedFigure; StatTile: typeof StatTile; CoverageBar: typeof CoverageBar; GroupedList: typeof GroupedList; TransactionTable: typeof TransactionTable;
      EvidenceDrawer: typeof EvidenceDrawer; StatementPageViewer: typeof StatementPageViewer; LedgerPhotoViewer: typeof LedgerPhotoViewer; ReconcileMatch: typeof ReconcileMatch;
      CashFlowChart: typeof CashFlowChart; ForecastFan: typeof ForecastFan; AffordabilityWaterfall: typeof AffordabilityWaterfall; ScheduleCompare: typeof ScheduleCompare; CalibrationChart: typeof CalibrationChart;
      Toolbar: typeof Toolbar; Sidebar: typeof Sidebar; TourBar: typeof TourBar; AppIcon: typeof AppIcon; Card: typeof Card;
      Banner: typeof Banner; AlertCard: typeof AlertCard; ChangeSummary: typeof ChangeSummary; EmptyState: typeof EmptyState;
      ShareCard: typeof ShareCard; QRCode: typeof QRCode; Masked: typeof Masked;
      PrivacyProvider: typeof PrivacyProvider; usePrivacy: typeof usePrivacy; LangProvider: typeof LangProvider; useLang: typeof useLang;
      format: { formatBDT: typeof formatBDT; formatDate: typeof formatDate; formatNumber: typeof formatNumber };
      mask: { maskName: typeof maskName; maskPhone: typeof maskPhone; maskId: typeof maskId; maskText: typeof maskText };
      screens: { PortfolioScreen: typeof PortfolioScreen; EvidenceMapScreen: typeof EvidenceMapScreen; AssessmentScreen: typeof AssessmentScreen; AlertsScreen: typeof AlertsScreen; PassportScreen: typeof PassportScreen };
      fixtures: Record<string, unknown>;
      demos: Record<string, () => JSX.Element>;
    };
  }
}
