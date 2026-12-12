// Synthetic demo data for one borrower (Rina) and a seeded portfolio.
// Shapes follow FRONTEND.md §8.2. Every number here is pre-computed: components only lay it out.
// Phone numbers use the unallocated 010 prefix so none can belong to a real person.
import type { Provenance } from './util';

export type BorrowerStatus = 'healthy' | 'watch' | 'alert' | 'stale' | 'insufficient_evidence' | 'new';

export interface BorrowerSummary {
  id: string; name: string; occupation: string; area: string; status: BorrowerStatus;
  lastUpdated: string; daysSinceUpdate: number; openAlerts: number;
  nextInstalment?: { date: string; amount: number }; leanWeeksNext4: number; synthetic: true;
}

export const borrowers: BorrowerSummary[] = [
  { id: 'rina', name: 'Rina Begum', occupation: 'Tea-stall owner', area: 'Mirpur 10', status: 'watch', lastUpdated: '2026-12-04', daysSinceUpdate: 0, openAlerts: 1, nextInstalment: { date: '2026-12-08', amount: 1500 }, leanWeeksNext4: 1, synthetic: true },
  { id: 'moriom', name: 'Moriom Khatun', occupation: 'Vegetable vendor', area: 'Kawran Bazar', status: 'alert', lastUpdated: '2026-12-03', daysSinceUpdate: 1, openAlerts: 2, nextInstalment: { date: '2026-12-07', amount: 1200 }, leanWeeksNext4: 2, synthetic: true },
  { id: 'shahana', name: 'Shahana Akter', occupation: 'Tailor', area: 'Mohammadpur', status: 'healthy', lastUpdated: '2026-12-02', daysSinceUpdate: 2, openAlerts: 0, nextInstalment: { date: '2026-12-09', amount: 1800 }, leanWeeksNext4: 0, synthetic: true },
  { id: 'nasima', name: 'Nasima Parvin', occupation: 'Poultry rearing', area: 'Savar', status: 'stale', lastUpdated: '2026-11-11', daysSinceUpdate: 23, openAlerts: 1, nextInstalment: { date: '2026-12-10', amount: 1000 }, leanWeeksNext4: 0, synthetic: true },
  { id: 'ayesha', name: 'Ayesha Siddika', occupation: 'Beauty parlour', area: 'Uttara', status: 'insufficient_evidence', lastUpdated: '2026-12-01', daysSinceUpdate: 3, openAlerts: 0, leanWeeksNext4: 0, synthetic: true },
  { id: 'kulsum', name: 'Kulsum Begum', occupation: 'Fish seller', area: 'Keraniganj', status: 'healthy', lastUpdated: '2026-12-03', daysSinceUpdate: 1, openAlerts: 0, nextInstalment: { date: '2026-12-08', amount: 1400 }, leanWeeksNext4: 0, synthetic: true },
  { id: 'jahanara', name: 'Jahanara Bibi', occupation: 'Grocery (mudi dokan)', area: 'Badda', status: 'watch', lastUpdated: '2026-12-02', daysSinceUpdate: 2, openAlerts: 0, nextInstalment: { date: '2026-12-11', amount: 2000 }, leanWeeksNext4: 1, synthetic: true },
  { id: 'rokeya', name: 'Rokeya Sultana', occupation: 'Handicrafts', area: 'Bashundhara', status: 'new', lastUpdated: '2026-12-04', daysSinceUpdate: 0, openAlerts: 0, leanWeeksNext4: 0, synthetic: true },
];

export const rina = {
  id: 'rina', name: 'Rina Begum', occupation: 'Tea-stall owner', area: 'Mirpur 10, Dhaka',
  phone: '01000000089', wallet: 'AC-00004821', status: 'watch' as BorrowerStatus,
  lastUpdated: '2026-12-04', dataRange: { from: '2026-08-17', to: '2026-12-06' }, weeksOfRecords: 16,
  coverage: { observed: 0.62, declared: 0.3, unknown: 0.08 },
};

const W = ['2026-08-17', '2026-08-24', '2026-08-31', '2026-09-07', '2026-09-14', '2026-09-21', '2026-09-28', '2026-10-05', '2026-10-12', '2026-10-19', '2026-10-26', '2026-11-02', '2026-11-09', '2026-11-16', '2026-11-23', '2026-11-30'];
const IN = [14200, 15100, 13600, 9400, 8900, 13900, 15400, 16200, 15000, 12600, 9300, 14400, 15200, 15800, 14100, 9850];
const OUT = [10100, 10600, 9900, 8200, 7900, 10200, 10800, 11300, 10700, 9600, 8100, 10300, 10700, 11000, 10200, 8300];
export interface WeeklyPoint { weekStart: string; inflow: number; outflow: number; lean: boolean }
export const weekly: WeeklyPoint[] = W.map((weekStart, i) => ({ weekStart, inflow: IN[i], outflow: OUT[i], lean: IN[i] < 11000 }));
export const existingInstalment = 1500;

export const summary = {
  avgWeeklyIncome: 13306, volatility: 19.4, leanWeeks: 4, obligations: 1500, reconciledLastWeek: 9850,
};

export interface ForecastPoint { weekStart: string; horizon: number; p25: number; p50: number; p75: number; baseline: number }
const FW = ['2026-12-07', '2026-12-14', '2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11', '2027-01-18', '2027-01-25', '2027-02-01', '2027-02-08', '2027-02-15', '2027-02-22'];
const P25 = [12300, 11600, 12100, 12000, 11400, 11200, 11000, 10700, 10500, 10300, 10100, 9900];
const P50 = [14000, 13400, 14000, 13900, 13700, 13600, 13500, 13400, 13300, 13300, 13200, 13100];
const P75 = [15600, 15100, 15800, 15700, 15900, 16000, 16100, 16200, 16300, 16400, 16500, 16600];
export const forecast: ForecastPoint[] = FW.map((weekStart, i) => ({ weekStart, horizon: i + 1, p25: P25[i], p50: P50[i], p75: P75[i], baseline: 13500 }));

export type WaterfallKind = 'start' | 'plus' | 'minus' | 'subtotal' | 'cap' | 'result';
export interface WaterfallStep { key: string; label: string; labelBn: string; value: number; kind: WaterfallKind; provenance: Provenance; note?: string }
export const affordability: WaterfallStep[] = [
  { key: 'income', label: 'Conservative business income (P25)', labelBn: 'ব্যবসার সতর্ক আয় অনুমান (P25)', value: 12000, kind: 'start', provenance: 'forecast', note: 'Average P25, weeks 1–4' },
  { key: 'other_income', label: 'Other household income', labelBn: 'পরিবারের অন্যান্য আয়', value: 2000, kind: 'plus', provenance: 'declared', note: 'Husband, day labour' },
  { key: 'business', label: 'Business expenses', labelBn: 'ব্যবসার খরচ', value: -4000, kind: 'minus', provenance: 'declared' },
  { key: 'household', label: 'Household expenses', labelBn: 'সংসারের খরচ', value: -5250, kind: 'minus', provenance: 'declared' },
  { key: 'instalments', label: 'Existing instalments', labelBn: 'চলমান কিস্তি', value: -1500, kind: 'minus', provenance: 'observed' },
  { key: 'buffer', label: 'Safety buffer', labelBn: 'নিরাপত্তা সঞ্চয়', value: -1750, kind: 'minus', provenance: 'inferred', note: 'Lender policy: 12.5% of income' },
  { key: 'remaining', label: 'Remaining capacity', labelBn: 'অবশিষ্ট সামর্থ্য', value: 1500, kind: 'subtotal', provenance: 'forecast' },
  { key: 'cap', label: 'Lender policy cap', labelBn: 'প্রতিষ্ঠানের সীমা', value: 2100, kind: 'cap', provenance: 'declared', note: '15% of conservative income' },
  { key: 'recommended', label: 'Recommended maximum instalment', labelBn: 'সুপারিশকৃত সর্বোচ্চ কিস্তি', value: 1500, kind: 'result', provenance: 'forecast' },
];

const SW = ['2026-12-07', '2026-12-14', '2026-12-21', '2026-12-28', '2027-01-04', '2027-01-11', '2027-01-18', '2027-01-25', '2027-02-01', '2027-02-08', '2027-02-15', '2027-02-22', '2027-03-01', '2027-03-08', '2027-03-15', '2027-03-22'];
const CAP = [1700, 1250, 1650, 1600, 1550, 1200, 1700, 1650, 1600, 1300, 1700, 1750, 1650, 1350, 1700, 1800];
const FIT = [1500, 1100, 1500, 1500, 1450, 1150, 1500, 1500, 1450, 1300, 1500, 1500, 1450, 1400, 1300, 1300];
export interface ScheduleWeek { weekStart: string; rigid: number; fitted: number; capacityP25: number }
export const schedule = {
  weeks: SW.map((weekStart, i): ScheduleWeek => ({ weekStart, rigid: 1400, fitted: FIT[i], capacityP25: CAP[i] })),
  rigid: { principal: 20000, serviceCharge: 2400, totalRepayment: 22400, maturity: '2027-03-22', pressureWeeks: 4 },
  fitted: { principal: 20000, serviceCharge: 2400, totalRepayment: 22400, maturity: '2027-03-22', pressureWeeks: 1 },
  constraints: ['Max shift ±300 BDT per week', 'Minimum instalment BDT 1,100', 'Maturity unchanged', 'Total repayment unchanged'],
};

export interface Txn {
  id: string; date: string; description: string; amount: number; direction: 'in' | 'out'; category: string;
  confidence: number; reason: string; provenance: Provenance; row: number;
  flags: Array<'possible_lender_payment' | 'balance_inconsistency' | 'possible_duplicate'>;
  correction?: { from: string; to: string; by: string; at: string };
}
export const transactions: Txn[] = [
  { id: 't1', date: '2026-11-30', description: 'Cash in · Agent 3391', amount: 2000, direction: 'in', category: 'Business income', confidence: 0.62, reason: 'Evening cash-in after market hours', provenance: 'observed', row: 0, flags: [], correction: { from: 'Cash-in (unclassified)', to: 'Business income', by: 'Officer Tania', at: '2026-12-04' } },
  { id: 't2', date: '2026-12-01', description: 'Merchant payment received · TrxID 9F4KD2821', amount: 1500, direction: 'in', category: 'Business income', confidence: 0.91, reason: 'Recurring payee, weekly cadence', provenance: 'observed', row: 1, flags: ['possible_duplicate'] },
  { id: 't3', date: '2026-12-01', description: 'Payment · Tea leaf wholesaler', amount: 2200, direction: 'out', category: 'Business expense', confidence: 0.88, reason: 'Known supplier, every Monday', provenance: 'observed', row: 2, flags: [] },
  { id: 't4', date: '2026-12-02', description: 'Send money to 01000000731', amount: 1500, direction: 'out', category: 'Loan repayment', confidence: 0.82, reason: 'Same amount every Tuesday', provenance: 'observed', row: 3, flags: ['possible_lender_payment'] },
  { id: 't5', date: '2026-12-03', description: 'Mobile recharge', amount: 200, direction: 'out', category: 'Household', confidence: 0.95, reason: 'Recharge pattern', provenance: 'observed', row: 4, flags: [] },
  { id: 't6', date: '2026-12-03', description: 'Received from 01000000905', amount: 2850, direction: 'in', category: 'Business income', confidence: 0.77, reason: 'Many small senders, weekday daytime', provenance: 'observed', row: 5, flags: [] },
  { id: 't7', date: '2026-12-04', description: 'Cash out · Agent 1180', amount: 3000, direction: 'out', category: 'Household', confidence: 0.58, reason: 'Cash-out may be household or stock purchase', provenance: 'inferred', row: 6, flags: ['balance_inconsistency'] },
  { id: 't8', date: '2026-12-05', description: 'Payment · Milk supplier', amount: 650, direction: 'out', category: 'Business expense', confidence: 0.86, reason: 'Known supplier', provenance: 'observed', row: 7, flags: [] },
];

// ---------- synthetic statement page (PDF points, top-left origin) ----------
export interface StatementRow { date: string; trx: string; desc: string; pii?: string; debit?: number; credit?: number; balance: number; bbox: [number, number, number, number] }
const ROW_TOP = 212, ROW_H = 24;
const rows: Omit<StatementRow, 'bbox'>[] = [
  { date: '30/11/26', trx: '7HQ2K1180', desc: 'Cash in · Agent 3391', credit: 2000, balance: 4350 },
  { date: '01/12/26', trx: '9F4KD2821', desc: 'Merchant payment received', credit: 1500, balance: 5850 },
  { date: '01/12/26', trx: '9F4LA0377', desc: 'Payment · Tea leaf wholesaler', debit: 2200, balance: 3650 },
  { date: '02/12/26', trx: '9F5BC6610', desc: 'Send money to', pii: '01000000731', debit: 1500, balance: 2150 },
  { date: '03/12/26', trx: '9F6DE1945', desc: 'Mobile recharge', debit: 200, balance: 1950 },
  { date: '03/12/26', trx: '9F6FX3302', desc: 'Received from', pii: '01000000905', credit: 2850, balance: 4800 },
  { date: '04/12/26', trx: '9F7GH8814', desc: 'Cash out · Agent 1180', debit: 3000, balance: 1700 },
  { date: '05/12/26', trx: '9F8JK2290', desc: 'Payment · Milk supplier', debit: 650, balance: 1050 },
];
export const statementPage = {
  documentId: 'doc-rina-dec', page: 1, widthPt: 595, heightPt: 842,
  holder: 'Rina Begum', wallet: '01000000089', period: '30 Nov – 06 Dec 2026', opening: 2350,
  rows: rows.map((r, i): StatementRow => ({ ...r, bbox: [36, ROW_TOP + i * ROW_H, 559, ROW_TOP + i * ROW_H + ROW_H - 2] })),
  // names, phone and account numbers (x0, top, x1, bottom)
  piiBoxes: [[118, 104, 214, 120], [118, 124, 206, 140], ...rows.flatMap((r, i) => (r.pii ? [[263, ROW_TOP + i * ROW_H + 3, 330, ROW_TOP + i * ROW_H + 19]] : []))] as [number, number, number, number][],
};

// ---------- halkhata (paper ledger) ----------
export interface LedgerEntry { id: string; n: number; date: string; amount: number; type: 'income' | 'expense' | 'credit_given' | 'repayment_received'; note: string; marker: { x: number; y: number } }
export const ledger = {
  photo: { id: 'photo-1', width: 600, height: 800, takenAt: '2026-12-04T11:20:00' },
  entries: [
    { id: 'l1', n: 1, date: '2026-11-30', amount: 1200, type: 'income', note: 'চা বিক্রি', marker: { x: 0.105, y: 0.255 } },
    { id: 'l2', n: 2, date: '2026-12-01', amount: 1500, type: 'income', note: 'বিকাশে পেমেন্ট', marker: { x: 0.105, y: 0.355 } },
    { id: 'l3', n: 3, date: '2026-12-02', amount: 900, type: 'income', note: 'চা বিক্রি', marker: { x: 0.105, y: 0.455 } },
    { id: 'l4', n: 4, date: '2026-12-03', amount: 800, type: 'income', note: 'চা বিক্রি', marker: { x: 0.105, y: 0.555 } },
    { id: 'l5', n: 5, date: '2026-12-04', amount: 600, type: 'income', note: 'বিস্কুট বিক্রি', marker: { x: 0.105, y: 0.655 } },
    { id: 'l6', n: 6, date: '2026-12-04', amount: 450, type: 'expense', note: 'দুধ', marker: { x: 0.105, y: 0.755 } },
  ] as LedgerEntry[],
};

export const reconciliation = {
  match: {
    id: 'm1', score: 0.92,
    digital: { date: '2026-12-01', amount: 1500, direction: 'in', desc: 'Merchant payment received', row: 1 },
    ledger: { date: '2026-12-01', amount: 1500, type: 'income', note: 'বিকাশে পেমেন্ট', entry: 2 },
    reasons: ['Same amount (BDT 1,500)', 'Same date', 'Same direction (money in)', 'Ledger note says "paid by bKash"'],
  },
  summary: [
    { key: 'digital', label: 'Digital income records', value: 6350 },
    { key: 'ledger', label: 'Ledger income (photographed pages)', value: 5000 },
    { key: 'dup', label: 'Confirmed duplicate', value: -1500 },
    { key: 'total', label: 'Reconciled income estimate', value: 9850 },
  ],
};

export const calibration = {
  illustrative: true,
  rows: [
    { quantile: 'P25', target: 75, observed: 74 },
    { quantile: 'P50', target: 50, observed: 53 },
    { quantile: 'P75', target: 25, observed: 21 },
  ],
};

export const alert = {
  id: 'a1', type: 'falling_inflows', triggeredAt: '2026-12-04T15:05:00',
  titleBn: 'আয় কমে যাচ্ছে', titleEn: 'Falling inflows',
  bn: 'এই ঋণগ্রহীতার গত সপ্তাহের আয় আগের চার সপ্তাহের গড়ের চেয়ে ৩৪% কম। ১৪ ডিসেম্বরের সপ্তাহে কিস্তি দিতে চাপ হতে পারে। একজন নতুন প্রাপককে প্রতি সপ্তাহে ৭০০ টাকা পাঠানো হচ্ছে।',
  en: "Last week's income was 34% below the previous four-week average. The week of 14 Dec may be a repayment-pressure week. A new payee is receiving BDT 700 every week.",
  rule: '4-week average inflow down more than 20% · window 2 Nov – 6 Dec',
  facts: ['Week of 30 Nov inflow: BDT 9,850', 'Previous 4-week average: BDT 14,875', 'New outflow: BDT 700 weekly to an unregistered payee (inferred)', 'P50 for week of 14 Dec down 22%'],
  cached: true,
};

export const changes = [
  { area: 'Lean-week map', before: 'No lean week in next 4', after: 'Week of 14 Dec projected lean (P50 −22%)', tone: 'warning' },
  { area: 'Affordability', before: 'BDT 1,500', after: 'BDT 1,100', tone: 'critical' },
  { area: 'Schedule', before: '1 pressure week', after: '2 pressure weeks', tone: 'critical' },
  { area: 'Detected', before: '—', after: 'New recurring outflow BDT 700 weekly (inferred, confirm)', tone: 'info' },
] as const;

export const passport = {
  token: 'k7Qm2xLp',
  url: 'https://creditlens.app/p/k7Qm2xLp',
  createdAt: '2026-12-04T15:00:00', expiresAt: '2026-12-11T15:00:00',
  fields: ['Income summary', 'Lean weeks', 'Obligations', 'Repayment history'],
  fieldsBn: ['আয়ের সারাংশ', 'কম আয়ের সপ্তাহ', 'চলমান ঋণ', 'কিস্তি পরিশোধের ইতিহাস'],
  views: 3,
  accessLog: [
    { at: '2026-12-04T15:12:00', viewer: 'Lender (phone)' },
    { at: '2026-12-04T15:40:00', viewer: 'Unknown viewer' },
    { at: '2026-12-04T16:02:00', viewer: 'Lender (laptop)' },
  ],
};
