'use client';
import * as React from 'react';
import type { LucideIcon } from 'lucide-react';
import { X } from 'lucide-react';
import { cx } from '@/components/creditlens/util';

export interface CancelButtonProps {
  idle: { icon: LucideIcon; label: React.ReactNode };
  running: { label: React.ReactNode };
  durationMs: number;
  onComplete: () => void;
  onCancel?: () => void;
  /** aria-label and title for the cancel circle. */
  cancelLabel: string;
  variant?: 'filled' | 'destructive';
  disabled?: boolean;
  /** Return false to cancel the start. */
  onStart?: () => boolean | void;
}

type Phase = 'idle' | 'run' | 'merge';
const MORPH_MS = 350;

/** A button that runs for a fixed time and can be cancelled. The pill and the cancel circle split and merge with a goo filter that is only applied while they move. */
export function CancelButton({ idle, running, durationMs, onComplete, onCancel, cancelLabel, variant = 'filled', disabled, onStart }: CancelButtonProps) {
  const fid = 'cb-' + React.useId().replace(/:/g, '');
  const [phase, setPhase] = React.useState<Phase>('idle');
  const [morph, setMorph] = React.useState(false);
  const [note, setNote] = React.useState('');
  const timers = React.useRef<number[]>([]);
  const cbs = React.useRef({ onComplete, onCancel });
  cbs.current = { onComplete, onCancel };
  const mainRef = React.useRef<HTMLButtonElement>(null);
  const xRef = React.useRef<HTMLButtonElement>(null);
  const focusMain = React.useRef(false);
  const clear = () => { timers.current.forEach(window.clearTimeout); timers.current = []; };
  const later = (f: () => void, ms: number) => { timers.current.push(window.setTimeout(f, ms)); };
  React.useEffect(() => clear, []);
  React.useEffect(() => {
    if (phase === 'run') xRef.current?.focus();
    if (phase === 'idle' && focusMain.current) { focusMain.current = false; mainRef.current?.focus(); }
  }, [phase]);

  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const merge = (then: () => void) => {
    clear();
    const ms = reduced() ? 0 : MORPH_MS;
    setPhase('merge');
    setMorph(ms > 0);
    later(() => { setMorph(false); setPhase('idle'); then(); }, ms);
  };
  const start = () => {
    if (onStart?.() === false) return;
    setNote('');
    setPhase('run');
    setMorph(!reduced());
    later(() => setMorph(false), MORPH_MS);
    later(() => { setNote('Done'); merge(() => cbs.current.onComplete()); }, durationMs);
  };
  const cancel = () => {
    clear();
    setNote('Cancelled');
    cbs.current.onCancel?.();
    focusMain.current = true;
    merge(() => {});
  };

  const Idle = idle.icon;
  const run = phase === 'run';
  return (
    <span className={cx('cb', run && 'is-run', phase !== 'idle' && 'has-slot', disabled && phase === 'idle' && 'is-off')} data-variant={variant}
      style={{ ['--cb-ms' as string]: `${durationMs}ms` } as React.CSSProperties}
      onKeyDown={(e) => { if (e.key === 'Escape' && run) cancel(); }}>
      <svg width="0" height="0" className="cb__defs" aria-hidden focusable="false">
        <filter id={fid} colorInterpolationFilters="sRGB">
          <feGaussianBlur in="SourceGraphic" stdDeviation="6" result="b" />
          <feColorMatrix in="b" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 18 -7" />
        </filter>
      </svg>
      <span className="cb__bg" aria-hidden style={morph ? { filter: `url(#${fid})` } : undefined}>
        <span className="cb__bgpill" />
        <span className="cb__bgx" />
      </span>
      <span className="cb__clip" aria-hidden><span className={cx('cb__glow', run && 'is-on', phase === 'merge' && 'is-off')} /></span>
      <button ref={mainRef} type="button" className="cl-btn cl-btn--md cb__pill" disabled={disabled || phase !== 'idle'} aria-busy={run} onClick={start}>
        <span className="cb__labels">
          <span className={cx('cb__l', run && 'is-out')}><Idle size={16} strokeWidth={1.9} /><span>{idle.label}</span></span>
          <span className={cx('cb__l', !run && 'is-out')}><span>{running.label}</span></span>
        </span>
      </button>
      <button ref={xRef} type="button" className={cx('cb__x', !run && 'is-gone')} aria-label={cancelLabel} title={cancelLabel} disabled={!run} onClick={cancel}>
        <X size={16} strokeWidth={2.2} />
      </button>
      <span className="cl-sr" aria-live="polite">{run ? running.label : note}</span>
    </span>
  );
}
