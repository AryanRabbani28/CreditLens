'use client';
// Core controls: Button, SegmentedControl, Switch, StatusChip, ProvenanceTag, SyntheticBadge, TextField.
import * as React from 'react';
import type { LucideIcon } from 'lucide-react';
import {
  CircleCheck, Eye, TriangleAlert, Clock, CircleDashed, UserPlus, FileCheck2, NotebookPen, Sparkles, TrendingUp, Pencil, FlaskConical,
} from 'lucide-react';
import { cx, Lang, Provenance, useLang } from './util';
import type { BorrowerStatus } from '@/lib/data/types';

export const ICON = { size: 16, strokeWidth: 1.75 } as const;

// ---------------- Button ----------------
export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  /** filled = the one primary action per view; tinted = secondary emphasis; gray = neutral; plain = text-only; destructive = Decline / Revoke. */
  variant?: 'filled' | 'tinted' | 'gray' | 'plain' | 'destructive';
  size?: 'sm' | 'md' | 'lg';
  /** A lucide-react icon component, drawn before the label. */
  icon?: LucideIcon;
  iconAfter?: LucideIcon;
  block?: boolean;
}
export function Button({ variant = 'gray', size = 'md', icon: Icon, iconAfter: After, block, className, children, type = 'button', ...rest }: ButtonProps) {
  return (
    <button type={type} className={cx('cl-btn', `cl-btn--${variant}`, `cl-btn--${size}`, block && 'cl-btn--block', !children && 'cl-btn--icon', className)} {...rest}>
      {Icon && <Icon size={size === 'lg' ? 18 : 16} strokeWidth={1.9} />}
      {children && <span>{children}</span>}
      {After && <After size={16} strokeWidth={1.9} />}
    </button>
  );
}

// ---------------- SegmentedControl ----------------
export interface SegmentOption<V extends string = string> { value: V; label: React.ReactNode; icon?: LucideIcon }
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
export function SegmentedControl<V extends string = string>({ options, value, defaultValue, onChange, size = 'md', label, block }: SegmentedControlProps<V>) {
  const [inner, setInner] = React.useState<V>(defaultValue ?? options[0].value);
  const current = value ?? inner;
  const idx = Math.max(0, options.findIndex((o) => o.value === current));
  const select = (v: V) => { setInner(v); onChange?.(v); };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    const n = (idx + (e.key === 'ArrowRight' ? 1 : -1) + options.length) % options.length;
    select(options[n].value);
    (e.currentTarget.children[n + 1] as HTMLElement)?.focus();
  };
  return (
    <div role="radiogroup" aria-label={label} className={cx('cl-seg', `cl-seg--${size}`, block && 'cl-seg--block')} onKeyDown={onKey}
      style={{ ['--n' as string]: options.length, ['--i' as string]: idx } as React.CSSProperties}>
      <span className="cl-seg__thumb" aria-hidden />
      {options.map((o) => {
        const on = o.value === current;
        const I = o.icon;
        return (
          <button key={o.value} type="button" role="radio" aria-checked={on} tabIndex={on ? 0 : -1} className={cx('cl-seg__item', on && 'is-on')} onClick={() => select(o.value)}>
            {I && <I size={14} strokeWidth={1.9} />}
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

// ---------------- Switch ----------------
export interface SwitchProps {
  checked?: boolean;
  defaultChecked?: boolean;
  onChange?: (v: boolean) => void;
  /** Visible label (required for accessibility; hide visually with labelHidden). */
  label: React.ReactNode;
  labelHidden?: boolean;
  disabled?: boolean;
}
export function Switch({ checked, defaultChecked = false, onChange, label, labelHidden, disabled }: SwitchProps) {
  const [inner, setInner] = React.useState(defaultChecked);
  const on = checked ?? inner;
  return (
    <label className={cx('cl-switch', disabled && 'is-disabled')}>
      <span className={cx('cl-switch__label', labelHidden && 'cl-sr')}>{label}</span>
      <button type="button" role="switch" aria-checked={on} disabled={disabled} className={cx('cl-switch__track', on && 'is-on')}
        onClick={() => { setInner(!on); onChange?.(!on); }}>
        <span className="cl-switch__knob" />
      </button>
    </label>
  );
}

// ---------------- StatusChip ----------------
const STATUS: Record<BorrowerStatus, { en: string; bn: string; tone: string; icon: React.ComponentType<any> }> = {
  healthy: { en: 'Healthy', bn: 'স্বাভাবিক', tone: 'positive', icon: CircleCheck },
  watch: { en: 'Watch', bn: 'নজরে রাখুন', tone: 'warning', icon: Eye },
  alert: { en: 'Alert', bn: 'সতর্কতা', tone: 'critical', icon: TriangleAlert },
  stale: { en: 'Stale records', bn: 'পুরনো তথ্য', tone: 'neutral', icon: Clock },
  insufficient_evidence: { en: 'Insufficient evidence', bn: 'অপর্যাপ্ত প্রমাণ', tone: 'info', icon: CircleDashed },
  new: { en: 'New applicant', bn: 'নতুন আবেদন', tone: 'brand', icon: UserPlus },
};
export interface StatusChipProps {
  status: BorrowerStatus;
  lang?: Lang;
  /** e.g. "23 days" shown after the label for stale records. */
  detail?: string;
  size?: 'sm' | 'md';
}
/** Portfolio health status. Never a score, grade, probability or risk level. */
export function StatusChip({ status, lang, detail, size = 'md' }: StatusChipProps) {
  const ctx = useLang();
  const l = lang ?? ctx;
  const s = STATUS[status];
  const I = s.icon;
  return (
    <span className={cx('cl-chip', `cl-chip--${s.tone}`, `cl-chip--${size}`, l === 'bn' && 'cl-bn')}>
      <I size={size === 'sm' ? 12 : 14} strokeWidth={2} aria-hidden />
      {s[l]}
      {detail && <span className="cl-chip__detail">· {detail}</span>}
    </span>
  );
}

// ---------------- ProvenanceTag ----------------
const PROV: Record<Provenance, { en: string; bn: string; icon: React.ComponentType<any> }> = {
  observed: { en: 'Observed', bn: 'পর্যবেক্ষিত', icon: FileCheck2 },
  declared: { en: 'Declared', bn: 'ঘোষিত', icon: NotebookPen },
  inferred: { en: 'Inferred', bn: 'অনুমিত', icon: Sparkles },
  forecast: { en: 'Forecast', bn: 'পূর্বাভাস', icon: TrendingUp },
};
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
export function ProvenanceTag({ kind, source, corrected, lang, compact }: ProvenanceTagProps) {
  const ctx = useLang();
  const l = lang ?? ctx;
  const p = PROV[kind];
  const I = p.icon;
  const text = source ? `${p[l]} · ${source}` : p[l];
  return (
    <span className={cx('cl-prov', `cl-prov--${kind}`, compact && 'cl-prov--compact', l === 'bn' && 'cl-bn')} title={compact ? text : undefined} aria-label={compact ? text : undefined}>
      <I size={12} strokeWidth={2} aria-hidden />
      {!compact && <span>{text}</span>}
      {corrected && (
        <span className="cl-prov__corr" title="Corrected by officer" aria-label="Corrected by officer"><Pencil size={10} strokeWidth={2.2} /></span>
      )}
    </span>
  );
}

// ---------------- SyntheticBadge ----------------
export interface SyntheticBadgeProps {
  /** synthetic = "Synthetic demo data" (global chrome); mockup = Round 1 label; illustrative = model card before evaluation. */
  variant?: 'synthetic' | 'mockup' | 'illustrative';
}
export function SyntheticBadge({ variant = 'synthetic' }: SyntheticBadgeProps) {
  const label = variant === 'mockup' ? 'Static mockup · synthetic data' : variant === 'illustrative' ? 'Illustrative — evaluation runs Dec 19–20' : 'Synthetic demo data';
  return (
    <span className={cx('cl-synth', `cl-synth--${variant}`)}>
      <FlaskConical size={12} strokeWidth={2} aria-hidden />
      {label}
    </span>
  );
}

// ---------------- TextField ----------------
export interface TextFieldProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label: React.ReactNode;
  hint?: React.ReactNode;
  error?: React.ReactNode;
  /** Unit shown inside the field's trailing edge, e.g. "BDT". */
  suffix?: React.ReactNode;
  size?: 'md' | 'lg';
}
export function TextField({ label, hint, error, suffix, size = 'md', id, className, ...rest }: TextFieldProps) {
  const auto = React.useId();
  const fid = id ?? auto;
  return (
    <div className={cx('cl-field', `cl-field--${size}`, error && 'is-error', className)}>
      <label htmlFor={fid} className="cl-field__label">{label}</label>
      <div className="cl-field__box">
        <input id={fid} aria-invalid={!!error} aria-describedby={hint || error ? fid + '-d' : undefined} {...rest} />
        {suffix && <span className="cl-field__suffix">{suffix}</span>}
      </div>
      {(error || hint) && <div id={fid + '-d'} className={cx('cl-field__hint', error && 'is-error')}>{error ?? hint}</div>}
    </div>
  );
}
