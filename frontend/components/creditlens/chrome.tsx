'use client';
// App chrome: AppIcon, Toolbar, Sidebar, TourBar.
import * as React from 'react';
import type { LucideIcon } from 'lucide-react';
import { ArrowLeft, ArrowRight, EyeOff, Eye } from 'lucide-react';
import { cx, Lang, usePrivacy } from './util';
import { Button, SegmentedControl, SyntheticBadge } from './core';

// ---------------- AppIcon ----------------
export interface AppIconProps { size?: number; /** 'icon' = squircle tile; 'glyph' = the lens mark alone in currentColor. */ variant?: 'icon' | 'glyph' }
/** Proposed CreditLens mark: a lens over a rising bar. Uses tokens, so it follows the theme. */
export function AppIcon({ size = 28, variant = 'icon' }: AppIconProps) {
  if (variant === 'glyph') {
    return (
      <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden className="cl-glyph">
        <circle cx="14" cy="14" r="9" fill="none" stroke="currentColor" strokeWidth="2.6" />
        <path d="M20.6 20.6 L27 27" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" />
        <rect x="9.5" y="14" width="2.6" height="5" rx="1.3" fill="currentColor" />
        <rect x="12.9" y="11" width="2.6" height="8" rx="1.3" fill="currentColor" />
        <rect x="16.3" y="8.5" width="2.6" height="10.5" rx="1.3" fill="currentColor" />
      </svg>
    );
  }
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden className="cl-appicon">
      <rect width="64" height="64" rx="14.5" className="cl-appicon__bg" />
      <g transform="translate(8 8) scale(1.5)">
        <circle cx="14" cy="14" r="9" fill="none" className="cl-appicon__fg-s" strokeWidth="2.6" />
        <path d="M20.6 20.6 L27 27" className="cl-appicon__fg-s" strokeWidth="2.8" strokeLinecap="round" />
        <rect x="9.5" y="14" width="2.6" height="5" rx="1.3" className="cl-appicon__fg" />
        <rect x="12.9" y="11" width="2.6" height="8" rx="1.3" className="cl-appicon__fg" />
        <rect x="16.3" y="8.5" width="2.6" height="10.5" rx="1.3" className="cl-appicon__fg" />
      </g>
    </svg>
  );
}

// ---------------- Toolbar ----------------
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
export function Toolbar({ branch = 'Mirpur branch', title, lang = 'en', onLangChange, officer = 'TA', synthetic = true, inline }: ToolbarProps) {
  const { enabled, setEnabled } = usePrivacy();
  return (
    <header className={cx('cl-toolbar', inline && 'is-inline')}>
      <div className="cl-toolbar__lead">
        <AppIcon size={26} />
        <span className="cl-wordmark">CreditLens</span>
        <span className="cl-toolbar__sep" aria-hidden />
        <span className="cl-toolbar__branch">{branch}</span>
      </div>
      {title && <div className="cl-toolbar__title">{title}</div>}
      <div className="cl-toolbar__trail">
        {synthetic && <SyntheticBadge variant={synthetic === 'mockup' ? 'mockup' : 'synthetic'} />}
        <SegmentedControl size="sm" label="Language" value={lang} onChange={(v) => onLangChange?.(v as Lang)}
          options={[{ value: 'en', label: 'EN' }, { value: 'bn', label: <span className="cl-bn">বাংলা</span> }]} />
        <button type="button" className={cx('cl-privacy', enabled && 'is-on')} aria-pressed={enabled} aria-label={enabled ? 'Privacy mode on' : 'Privacy mode off'} onClick={() => setEnabled(!enabled)} title="Privacy mode (Shift+P)">
          {enabled ? <EyeOff size={15} strokeWidth={2} /> : <Eye size={15} strokeWidth={2} />}
          <span>{enabled ? 'Privacy mode on' : 'Privacy mode'}</span>
        </button>
        <span className="cl-avatar" aria-label={`Signed in officer ${officer}`}>{officer}</span>
      </div>
    </header>
  );
}

// ---------------- Sidebar ----------------
export interface SidebarItem { id: string; label: React.ReactNode; icon?: LucideIcon; badge?: number | string; badgeTone?: 'critical' | 'neutral'; disabled?: boolean }
export interface SidebarSection { id: string; label?: string; items: SidebarItem[] }
export interface SidebarProps {
  sections: SidebarSection[];
  value?: string;
  onChange?: (id: string) => void;
  /** A header block above the sections (e.g. the borrower card on profile pages). */
  header?: React.ReactNode;
  footer?: React.ReactNode;
}
/** macOS-style source list on glass. Borrower profile tabs live here at 1280px+, and become a segmented tab strip below 768px. */
export function Sidebar({ sections, value, onChange, header, footer }: SidebarProps) {
  return (
    <nav className="cl-sidebar" aria-label="Sections">
      {header && <div className="cl-sidebar__header">{header}</div>}
      {sections.map((s) => (
        <div key={s.id} className="cl-sidebar__section">
          {s.label && <div className="cl-sidebar__label">{s.label}</div>}
          <ul>
            {s.items.map((it) => {
              const I = it.icon;
              const on = it.id === value;
              return (
                <li key={it.id}>
                  <button type="button" className={cx('cl-sidebar__item', on && 'is-on')} aria-current={on ? 'page' : undefined} disabled={it.disabled} onClick={() => onChange?.(it.id)}>
                    {I && <I size={17} strokeWidth={1.75} />}
                    <span className="cl-sidebar__text">{it.label}</span>
                    {it.badge != null && <span className={cx('cl-sidebar__badge', it.badgeTone === 'critical' && 'is-critical')}>{it.badge}</span>}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
      {footer && <div className="cl-sidebar__footer">{footer}</div>}
    </nav>
  );
}

// ---------------- TourBar ----------------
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
export function TourBar({ step, total, title, caption, onBack, onNext, inline }: TourBarProps) {
  return (
    <div className={cx('cl-tour', inline && 'is-inline')} role="region" aria-label="Guided tour">
      <svg className="cl-tour__ring" width="34" height="34" viewBox="0 0 34 34" aria-hidden>
        <circle cx="17" cy="17" r="14" className="cl-tour__ring-track" />
        <circle cx="17" cy="17" r="14" className="cl-tour__ring-fill" pathLength={100} strokeDasharray={`${(step / total) * 100} 100`} transform="rotate(-90 17 17)" />
        <text x="17" y="21" textAnchor="middle" className="cl-tour__ring-n">{step}</text>
      </svg>
      <div className="cl-tour__text">
        <div className="cl-tour__step">Step {step} of {total} · <b>{title}</b></div>
        <div className="cl-tour__caption">{caption}</div>
      </div>
      <div className="cl-tour__actions">
        <Button variant="gray" icon={ArrowLeft} onClick={onBack} disabled={step <= 1}>Back</Button>
        <Button variant="filled" iconAfter={ArrowRight} onClick={onNext}>{step >= total ? 'Finish' : 'Next'}</Button>
      </div>
    </div>
  );
}
