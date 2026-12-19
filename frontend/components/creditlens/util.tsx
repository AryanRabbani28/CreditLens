'use client';
// Shared helpers: formatting, masking, privacy + language context, sizing.
// In the Next.js app these live in lib/format.ts, lib/mask.ts and components/privacy/.
import * as React from 'react';
import { BN } from './bn';

export type Lang = 'en' | 'bn';
export type Provenance = 'observed' | 'declared' | 'inferred' | 'forecast';

export const cx = (...a: Array<string | false | null | undefined | 0 | 0n>) => a.filter(Boolean).join(' ');

const nf = { en: new Intl.NumberFormat('en-IN'), bn: new Intl.NumberFormat('bn-BD') };

/** 12000 -> "12,000" (en-IN lakh grouping: 18,00,000) or "১২,০০০" (bn-BD). */
export function formatNumber(n: number, lang: Lang = 'en'): string {
  return nf[lang].format(n);
}

/** One formatter for money. Uses a true minus sign (−) for negatives. */
export function formatBDT(n: number, opts: { lang?: Lang; sign?: boolean; unit?: boolean } = {}): string {
  const { lang = 'en', sign = false, unit = true } = opts;
  const body = formatNumber(Math.abs(n), lang);
  const pre = n < 0 ? '−' : sign && n > 0 ? '+' : '';
  if (!unit) return pre + body;
  return lang === 'bn' ? `${pre}৳${body}` : `${pre}BDT ${body}`;
}

/** A TracedValue's number in its unit: BDT, weeks, percent or a plain count. */
export function formatUnit(n: number, unit: 'BDT' | 'weeks' | 'percent' | 'count', lang: Lang = 'en', sign = false): string {
  if (unit === 'BDT') return formatBDT(n, { lang, sign });
  if (unit === 'percent') return `${formatNumber(n, lang)}%`;
  if (unit === 'weeks') return `${formatNumber(n, lang)} ${lang === 'bn' ? 'সপ্তাহ' : n === 1 ? 'week' : 'weeks'}`;
  return formatNumber(n, lang);
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const df = {
  bn: new Intl.DateTimeFormat('bn-BD', { day: 'numeric', month: 'short', year: 'numeric' }),
  bnShort: new Intl.DateTimeFormat('bn-BD', { day: 'numeric', month: 'short' }),
};
/** "14 Dec 2026" / "14 Dec" (short). Dates are ISO yyyy-mm-dd, read as local dates. */
export function formatDate(iso: string, opts: { lang?: Lang; short?: boolean } = {}): string {
  const { lang = 'en', short = false } = opts;
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  const dt = new Date(y, m - 1, d);
  if (lang === 'bn') return (short ? df.bnShort : df.bn).format(dt);
  return short ? `${d} ${MONTHS[m - 1]}` : `${d} ${MONTHS[m - 1]} ${y}`;
}
const dtf = {
  en: new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true, timeZone: 'Asia/Dhaka' }),
  bn: new Intl.DateTimeFormat('bn-BD', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true, timeZone: 'Asia/Dhaka' }),
};
/** "18 Dec 2026, 3:00 pm" in Bangladesh time, for full ISO timestamps (with offset) from the API. */
export function formatDateTime(iso: string, lang: Lang = 'en'): string {
  return dtf[lang].format(new Date(iso));
}
const wd = { en: new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long' }), bn: new Intl.DateTimeFormat('bn-BD', { weekday: 'long', day: 'numeric', month: 'long' }) };
/** "Friday, 4 December" (ISO yyyy-mm-dd read as a local date). */
export function formatWeekdayDate(iso: string, lang: Lang = 'en'): string {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  const dt = new Date(y, m - 1, d);
  if (lang === 'bn') return wd.bn.format(dt);
  const p = Object.fromEntries(wd.en.formatToParts(dt).map((x) => [x.type, x.value]));
  return `${p.weekday}, ${p.day} ${p.month}`;
}
export const weekOf =(iso: string, lang: Lang = 'en') =>
  lang === 'bn' ? `${formatDate(iso, { lang, short: true })} সপ্তাহ` : `Week of ${formatDate(iso, { short: true })}`;

// ---------- masking (one utility, used everywhere; never ad-hoc) ----------
export const maskName = (s: string) =>
  s.split(/(\s+)/).map((w) => (/^\s+$/.test(w) || !w ? w : w[0] + '*'.repeat(Math.max(w.length - 1, 1)))).join('');
const toLatin = (s: string) => s.replace(/[০-৯]/g, (c) => String(c.charCodeAt(0) - 0x09e6));
export const maskPhone = (s: string) => {
  const d = toLatin(s).replace(/\D/g, '');
  return d.length < 6 ? '•'.repeat(d.length) : d.slice(0, 3) + '*'.repeat(d.length - 5) + d.slice(-2);
};
export const maskId = (s: string) => '••••' + s.replace(/[^A-Za-z0-9]/g, '').slice(-4);
const escapeRe = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** Phones (separators and Bangla digits allowed), 10+ digit account numbers (also in groups) and transaction IDs; plus each word of `names` (e.g. the borrower's name typed into a note). */
export const maskText = (s: string, names: string[] = []) => {
  const words = [...new Set(names.flatMap((n) => n.split(/\s+/)).filter((w) => w.length > 1))];
  const out = s
    .replace(/(?<![0-9০-৯])(?:\+?88[ -]?)?[0০][ -]?[1১][3-9৩-৯](?:[ -]?[0-9০-৯]){8}(?![0-9০-৯])/g, (m) => maskPhone(m))
    .replace(/\b(TrxID|AC|ID)([\s:#-]*)([A-Z0-9]{6,})/gi, (_m, k, sep, id) => k + sep + maskId(id))
    .replace(/(?<![0-9০-৯])[0-9০-৯]{3,}(?:[ -][0-9০-৯]{3,})*(?![0-9০-৯])/g, (m) => (toLatin(m).replace(/\D/g, '').length >= 10 ? maskId(toLatin(m)) : m));
  return words.length ? out.replace(new RegExp(`\\b(${words.map(escapeRe).join('|')})\\b`, 'gi'), (w) => maskName(w)) : out;
};

export type MaskKind = 'name' | 'phone' | 'id' | 'text';
export const mask = (value: string, kind: MaskKind, names?: string[]) =>
  kind === 'name' ? maskName(value) : kind === 'phone' ? maskPhone(value) : kind === 'id' ? maskId(value) : maskText(value, names);

// ---------- privacy mode ----------
type PrivacyState = { enabled: boolean; setEnabled: (v: boolean) => void };
const PrivacyCtx = React.createContext<PrivacyState>({ enabled: false, setEnabled: () => {} });

export interface PrivacyProviderProps {
  /** Uncontrolled starting value. Demo Day default: true. */
  defaultEnabled?: boolean;
  enabled?: boolean;
  onChange?: (v: boolean) => void;
  children?: React.ReactNode;
}
export function PrivacyProvider({ defaultEnabled = false, enabled, onChange, children }: PrivacyProviderProps) {
  const [inner, setInner] = React.useState(defaultEnabled);
  const value = enabled ?? inner;
  const setEnabled = React.useCallback((v: boolean) => { setInner(v); onChange?.(v); }, [onChange]);
  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.shiftKey && (e.key === 'P' || e.key === 'p') && !(e.target as HTMLElement)?.closest?.('input,textarea')) setEnabled(!value); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [value, setEnabled]);
  return <PrivacyCtx.Provider value={{ enabled: value, setEnabled }}>{children}</PrivacyCtx.Provider>;
}
export const usePrivacy = () => React.useContext(PrivacyCtx);

export interface MaskedProps {
  value: string;
  kind?: MaskKind;
  /** Force masking regardless of context (printable views, public Passport). */
  force?: boolean;
  /** kind="text" only: names to hide inside the text as well. */
  names?: string[];
  className?: string;
}
/** Renders `value`, masked when privacy mode is on. */
export function Masked({ value, kind = 'name', force, names, className }: MaskedProps) {
  const { enabled } = usePrivacy();
  const on = force ?? enabled;
  return (
    <span className={cx('cl-masked', on && 'is-on', kind === 'id' && 'cl-mono', className)} title={on ? 'Hidden by privacy mode' : undefined}>
      {on ? mask(value, kind, names) : value}
    </span>
  );
}

// ---------- language ----------
const LangCtx = React.createContext<Lang>('en');
export const LangProvider = ({ lang, children }: { lang: Lang; children?: React.ReactNode }) => (
  <LangCtx.Provider value={lang}>{children}</LangCtx.Provider>
);
export const useLang = () => React.useContext(LangCtx);

/** Heading text: shows the Bangla from BN when the language is bn, else the English as given. */
export function T({ children }: { children: string }) {
  const bn = useLang() === 'bn' ? BN[children] : undefined;
  return bn ? <span lang="bn">{bn}</span> : <>{children}</>;
}

// ---------- layout ----------
/** Width of an element, tracked with ResizeObserver (charts lay out to it). */
export function useWidth<T extends HTMLElement>(fallback = 640): [React.RefObject<T | null>, number] {
  const ref = React.useRef<T>(null);
  const [w, setW] = React.useState(fallback);
  React.useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    setW(el.clientWidth || fallback);
    const ro = new ResizeObserver(([e]) => setW(Math.max(200, Math.round(e.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, [fallback]);
  return [ref, w];
}

/** Nice axis ticks: 0, 2,000, 4,000 … */
export function niceTicks(max: number, count = 4): number[] {
  if (max <= 0) return [0];
  const raw = max / count;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = 0; v <= max + step * 0.001; v += step) out.push(Math.round(v));
  if (out[out.length - 1] < max) out.push(out[out.length - 1] + step);
  return out;
}
export const compact = (n: number) => (Math.abs(n) >= 1000 ? `${+(n / 1000).toFixed(Math.abs(n) % 1000 ? 1 : 0)}K` : String(n));

/** A bar with a 4px rounded data end and a square baseline end. */
export function barPath(x: number, w: number, y0: number, y1: number, r = 4): string {
  const up = y1 < y0;
  const h = Math.abs(y1 - y0);
  const rr = Math.min(r, h, w / 2);
  if (h < 0.5) return '';
  if (up) {
    return `M${x},${y0} V${y1 + rr} Q${x},${y1} ${x + rr},${y1} H${x + w - rr} Q${x + w},${y1} ${x + w},${y1 + rr} V${y0} Z`;
  }
  return `M${x},${y0} V${y1 - rr} Q${x},${y1} ${x + rr},${y1} H${x + w - rr} Q${x + w},${y1} ${x + w},${y1 - rr} V${y0} Z`;
}
/** Horizontal bar: square at x0, rounded at x1. */
export function hbarPath(x0: number, x1: number, y: number, h: number, r = 4): string {
  const right = x1 > x0;
  const w = Math.abs(x1 - x0);
  const rr = Math.min(r, w, h / 2);
  if (w < 0.5) return '';
  if (right) return `M${x0},${y} H${x1 - rr} Q${x1},${y} ${x1},${y + rr} V${y + h - rr} Q${x1},${y + h} ${x1 - rr},${y + h} H${x0} Z`;
  return `M${x0},${y} H${x1 + rr} Q${x1},${y} ${x1},${y + rr} V${y + h - rr} Q${x1},${y + h} ${x1 + rr},${y + h} H${x0} Z`;
}
