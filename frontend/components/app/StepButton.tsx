'use client';
import * as React from 'react';
import type { LucideIcon } from 'lucide-react';
import { Check } from 'lucide-react';
import { cx } from '@/components/creditlens/util';

type Tone = 'blue' | 'purple' | 'teal' | 'indigo' | 'amber';
export interface Step { icon: LucideIcon; label: string; tone: Tone }
interface Done { label: React.ReactNode; meta?: React.ReactNode }
export interface StepButtonProps {
  idle: { icon: LucideIcon; label: React.ReactNode; meta?: React.ReactNode };
  steps: Step[];
  done: Done;
  /** Start in the done state. */
  complete?: boolean;
  /** Called on click; return false to cancel the run. */
  onStart?: () => boolean | void;
  onDone?: () => void;
  type?: 'button' | 'submit';
  disabled?: boolean;
  stepMs?: number;
  /** Look of the idle pill. */
  variant?: 'filled' | 'destructive';
}

type Phase = 'idle' | 'collapsing' | 'done' | number;

/** A button that plays a short sequence of checks, then settles on a done state. Animates transform, opacity and filter only. */
export function StepButton({ idle, steps, done, complete, onStart, onDone, type = 'button', disabled, stepMs = 600, variant = 'filled' }: StepButtonProps) {
  const [phase, setPhase] = React.useState<Phase>(complete ? 'done' : 'idle');
  const [check, setCheck] = React.useState(false);
  const [snap, setSnap] = React.useState<{ steps: Step[]; done: Done } | null>(null);
  const doneCb = React.useRef(onDone);
  doneCb.current = onDone;
  const cur = snap ?? { steps, done };
  const n = cur.steps.length;

  React.useEffect(() => { if (complete && phase === 'idle') setPhase('done'); }, [complete, phase]);

  React.useEffect(() => {
    if (typeof phase === 'number') {
      const t1 = window.setTimeout(() => setCheck(true), Math.max(0, stepMs - 150));
      const t2 = window.setTimeout(() => { setCheck(false); setPhase(phase + 1 < n ? phase + 1 : 'collapsing'); }, stepMs);
      return () => { window.clearTimeout(t1); window.clearTimeout(t2); };
    }
    if (phase === 'collapsing') {
      const t = window.setTimeout(() => { setPhase('done'); doneCb.current?.(); }, 350);
      return () => window.clearTimeout(t);
    }
  }, [phase, n, stepMs]);

  const click = () => {
    if (onStart?.() === false) return;
    setSnap({ steps, done });
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || steps.length === 0) {
      setPhase('done');
      onDone?.();
      return;
    }
    setPhase(0);
  };

  const running = typeof phase === 'number';
  const finished = phase === 'collapsing' || phase === 'done';
  const step = running ? cur.steps[phase] : null;
  const Idle = idle.icon;
  const Cur = step?.icon;
  const announce = running ? step!.label : finished ? cur.done.label : '';

  return (
    <span className="sb">
      <button type={type} className={cx('cl-btn', 'cl-btn--md', `cl-btn--${phase === 'idle' ? variant : 'filled'}`, 'sb__pill', finished && 'is-done')}
        disabled={disabled || running || finished} aria-busy={running} onClick={click}>
        <span className="sb__content" key={String(phase)}>
          {phase === 'idle' && <><Idle size={16} strokeWidth={1.9} /><span>{idle.label}</span>{idle.meta && <span className="sb__meta">{idle.meta}</span>}</>}
          {running && Cur && (
            <>
              <span className={cx('sb__tile', `sb__tile--${step!.tone}`)}><Cur size={14} strokeWidth={2} /></span>
              <span>{step!.label}</span>
              {check ? <Check size={14} strokeWidth={2.6} className="sb__ok" /> : <span className="sb__spin" aria-hidden />}
            </>
          )}
          {finished && (
            <>
              <span className="sb__tile sb__tile--done"><Check size={14} strokeWidth={2.6} /></span>
              <span>{cur.done.label}</span>{cur.done.meta && <span className="sb__meta">{cur.done.meta}</span>}
            </>
          )}
        </span>
      </button>
      <span className="sb__chips" aria-hidden>
        {cur.steps.map((s, j) => {
          const i = running ? phase : phase === 'idle' ? -1 : n;
          const d = j - i;
          const ad = Math.abs(d);
          const hide = phase === 'idle' || phase === 'done' || phase === 'collapsing' || ad === 0 || ad > 2;
          const opacity = hide ? 0 : ad === 1 ? 0.9 : 0.4;
          const scale = phase === 'collapsing' ? 0.6 : ad === 1 ? 0.94 : 0.88;
          const y = phase === 'collapsing' || hide ? 0 : d * 34;
          const I = s.icon;
          return (
            <span key={j} className="sb__chip" style={{ opacity, transform: `translate(-50%, -50%) translateY(${y}px) scale(${scale})`, filter: ad === 2 && !hide ? 'blur(1.5px)' : 'none' }}>
              <span className={cx('sb__tile', `sb__tile--${s.tone}`)}><I size={14} strokeWidth={2} /></span>
              <span>{s.label}</span>
              {d < 0 && <Check size={14} strokeWidth={2.6} className="sb__ok" />}
            </span>
          );
        })}
      </span>
      <span className="cl-sr" aria-live="polite">{announce}</span>
    </span>
  );
}
