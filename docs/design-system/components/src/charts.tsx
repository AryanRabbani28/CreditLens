// Charts, drawn as SVG (the Next.js app uses Recharts with the same tokens and specs; see claude-code.md).
// Specs: bars <= 24px, 4px rounded data end, square at the baseline; 2px lines; >= 8px end dots with a 2px surface ring;
// hairline solid gridlines; one axis; legend for >= 2 series; text in text tokens, never in series colours.
import * as React from 'react';
import { TriangleAlert } from 'lucide-react';
import { barPath, compact, cx, formatBDT, formatDate, Lang, niceTicks, useLang, useWidth, weekOf } from './util';
import type { ForecastPoint, ScheduleWeek, WaterfallStep } from './fixtures';
import { TracedFigure } from './data';
import { ProvenanceTag } from './core';

// ---------- shared pieces ----------
export interface LegendItem { key: string; label: React.ReactNode; mark: 'bar-in' | 'bar-out' | 'line' | 'line-in' | 'line-dash' | 'line-muted' | 'band' | 'lean' | 'pressure' | 'dot' | 'hatch' }
export function ChartLegend({ items }: { items: LegendItem[] }) {
  return (
    <ul className="cl-legend">
      {items.map((i) => (
        <li key={i.key}>
          {i.mark === 'pressure' ? <TriangleAlert size={12} strokeWidth={2.2} className="cl-legend__pressure" aria-hidden /> : <i className={`cl-legend__mark is-${i.mark}`} aria-hidden />}
          {i.label}
        </li>
      ))}
    </ul>
  );
}
function Tip({ x, w, children }: { x: number; w: number; children: React.ReactNode }) {
  const left = Math.min(Math.max(x, 90), w - 90);
  return <div className="cl-tip" style={{ left }} role="status">{children}</div>;
}
function TableView({ caption, head, rows }: { caption: string; head: string[]; rows: (string | number)[][] }) {
  return (
    <details className="cl-tableview">
      <summary>View as table</summary>
      <div className="cl-table-wrap">
        <table className="cl-table cl-table--compact">
          <caption className="cl-sr">{caption}</caption>
          <thead><tr>{head.map((h, i) => <th key={h} className={i ? 'is-num' : undefined} scope="col">{h}</th>)}</tr></thead>
          <tbody>{rows.map((r, ri) => <tr key={ri}>{r.map((c, i) => <td key={i} className={i ? 'is-num' : undefined}>{c}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </details>
  );
}

// ---------------- CashFlowChart ----------------
export interface CashFlowPoint { weekStart: string; inflow: number; outflow: number; lean: boolean; label?: string }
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
export function CashFlowChart({ data, obligations, height = 280, lang, onSelect, selectedIndex }: CashFlowChartProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const [ref, w] = useWidth<HTMLDivElement>(720);
  const [hover, setHover] = React.useState<number | null>(null);
  const m = { l: 52, r: 12, t: 26, b: 26 };
  const pw = w - m.l - m.r, ph = height - m.t - m.b;
  const tIn = niceTicks(Math.max(...data.map((d) => d.inflow)), 4);
  const tOut = niceTicks(Math.max(...data.map((d) => d.outflow)), 3);
  const top = tIn[tIn.length - 1], bot = tOut[tOut.length - 1];
  const y = (v: number) => m.t + ((top - v) / (top + bot)) * ph;
  const band = pw / data.length;
  const bw = Math.min(24, band * 0.56);
  const every = Math.ceil(46 / band);
  const y0 = y(0);
  const pid = 'clh' + React.useId().replace(/:/g, '');
  return (
    <div className="cl-chart" ref={ref}>
      <ChartLegend items={[
        { key: 'in', label: 'Inflow', mark: 'bar-in' },
        { key: 'out', label: 'Outflow', mark: 'bar-out' },
        ...(obligations ? [{ key: 'ob', label: `Existing instalment ${formatBDT(obligations, { lang: l })} (part of outflow)`, mark: 'hatch' as const }] : []),
        { key: 'lean', label: 'Lean week', mark: 'lean' as const },
      ]} />
      <svg width={w} height={height} role="img" aria-label={`Cash flow over ${data.length} periods. Lean periods: ${data.filter((d) => d.lean).length}.`}>
        <defs>
          <pattern id={pid} width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="5" height="5" className="c-out" /><line x1="1" y1="0" x2="1" y2="5" className="c-ob-hatch" />
          </pattern>
        </defs>
        {data.map((d, i) => d.lean && (
          <g key={'lean' + i}>
            <rect x={m.l + i * band + 1} y={m.t - 20} width={band - 2} height={ph + 20} rx={4} className="c-lean" />
            {band >= 34 && <text x={m.l + i * band + band / 2} y={m.t - 8} textAnchor="middle" className="c-lean-label">Lean</text>}
          </g>
        ))}
        {[...tIn.map((v) => v), ...tOut.slice(1).map((v) => -v)].map((v) => (
          <g key={'g' + v}>
            <line x1={m.l} x2={w - m.r} y1={y(v)} y2={y(v)} className={v === 0 ? 'c-zero' : 'c-grid'} />
            <text x={m.l - 8} y={y(v) + 4} textAnchor="end" className="c-tick">{v === 0 ? '0' : (v < 0 ? '−' : '') + compact(Math.abs(v))}</text>
          </g>
        ))}
        {(hover ?? selectedIndex) != null && <rect x={m.l + (hover ?? selectedIndex)! * band} y={m.t} width={band} height={ph} className="c-hover" />}
        {data.map((d, i) => {
          const x = m.l + i * band + (band - bw) / 2;
          return (
            <g key={d.weekStart}>
              <path d={barPath(x, bw, y0 - 1, y(d.inflow))} className="c-in" />
              {obligations != null && obligations < d.outflow ? (
                <>
                  <rect x={x} y={y0 + 1} width={bw} height={Math.max(0, y(-obligations) - y0 - 1)} fill={`url(#${pid})`} />
                  <path d={barPath(x, bw, y(-obligations) + 2, y(-d.outflow))} className="c-out" />
                </>
              ) : <path d={barPath(x, bw, y0 + 1, y(-d.outflow))} className="c-out" />}
            </g>
          );
        })}
        {data.map((d, i) => i % every === 0 && (
          <text key={'x' + i} x={m.l + i * band + band / 2} y={height - 8} textAnchor="middle" className="c-tick">{d.label ?? formatDate(d.weekStart, { lang: l, short: true })}</text>
        ))}
        {data.map((d, i) => (
          <rect key={'h' + i} x={m.l + i * band} y={m.t - 20} width={band} height={ph + 20} fill="transparent" style={{ cursor: onSelect ? 'pointer' : undefined }}
            onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} onClick={() => onSelect?.(d, i)} />
        ))}
      </svg>
      {hover != null && (
        <Tip x={m.l + hover * band + band / 2} w={w}>
          <b>{data[hover].label ?? weekOf(data[hover].weekStart, l)}</b>
          <span><i className="cl-legend__mark is-bar-in" />In <em>{formatBDT(data[hover].inflow, { lang: l })}</em></span>
          <span><i className="cl-legend__mark is-bar-out" />Out <em>{formatBDT(data[hover].outflow, { lang: l })}</em></span>
          <span className="cl-tip__net">Net <em>{formatBDT(data[hover].inflow - data[hover].outflow, { lang: l, sign: true })}</em></span>
          {data[hover].lean && <span className="cl-tip__lean">Lean week</span>}
        </Tip>
      )}
      <TableView caption="Cash flow by week" head={['Week', 'Inflow', 'Outflow', 'Lean']}
        rows={data.map((d) => [d.label ?? formatDate(d.weekStart, { short: true }), formatBDT(d.inflow), formatBDT(d.outflow), d.lean ? 'Yes' : ''])} />
    </div>
  );
}

// ---------------- ForecastFan ----------------
export interface ForecastFanProps {
  history: { weekStart: string; value: number }[];
  forecast: ForecastPoint[];
  showBaseline?: boolean;
  height?: number;
  lang?: Lang;
}
/** Observed income, then a P25–P75 band with the P50 line; horizon zones say how far to trust each week. */
export function ForecastFan({ history, forecast, showBaseline = false, height = 300, lang }: ForecastFanProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const [ref, w] = useWidth<HTMLDivElement>(720);
  const [hover, setHover] = React.useState<number | null>(null);
  const m = { l: 52, r: 64, t: 34, b: 26 };
  const pw = w - m.l - m.r, ph = height - m.t - m.b;
  const n = history.length + forecast.length;
  const band = pw / n;
  const x = (i: number) => m.l + (i + 0.5) * band;
  const vals = [...history.map((h) => h.value), ...forecast.flatMap((f) => [f.p25, f.p75])];
  const step = 4000;
  const lo = Math.max(0, Math.floor((Math.min(...vals) - 1000) / step) * step);
  const hi = Math.ceil((Math.max(...vals) + 500) / step) * step;
  const y = (v: number) => m.t + ((hi - v) / (hi - lo)) * ph;
  const ticks: number[] = []; for (let v = lo; v <= hi; v += step) ticks.push(v);
  const H = history.length;
  const todayX = m.l + H * band;
  const last = history[H - 1];
  const linePath = (pts: [number, number][]) => pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  const obs = linePath(history.map((h, i) => [x(i), y(h.value)]));
  const p50 = linePath([[x(H - 1), y(last.value)], ...forecast.map((f, i): [number, number] => [x(H + i), y(f.p50)])]);
  const bandPath = linePath([[x(H - 1), y(last.value)], ...forecast.map((f, i): [number, number] => [x(H + i), y(f.p75)])]) + ' ' +
    forecast.map((f, i) => `L${x(H + forecast.length - 1 - i).toFixed(1)},${y(forecast[forecast.length - 1 - i].p25).toFixed(1)}`).join(' ') + ` L${x(H - 1)},${y(last.value)} Z`;
  const z1 = Math.min(4, forecast.length), zoneW1 = z1 * band, zoneW2 = (forecast.length - z1) * band;
  const every = Math.ceil(46 / band);
  const yB = y(forecast[0].baseline), yP = y(forecast[forecast.length - 1].p50);
  const close = Math.abs(yB - yP) < 16;
  const labB = close ? (yB < yP ? Math.min(yB, yP) - 6 : Math.max(yB, yP) + 14) : yB + 4;
  const labP = close ? (yP <= yB ? Math.min(yB, yP) - 6 : Math.max(yB, yP) + 14) : yP + 4;
  const hv = hover == null ? null : hover < H ? { kind: 'obs' as const, h: history[hover] } : { kind: 'fc' as const, f: forecast[hover - H] };
  return (
    <div className="cl-chart" ref={ref}>
      <ChartLegend items={[
        { key: 'obs', label: 'Observed income', mark: 'line-in' },
        { key: 'p50', label: 'Forecast P50', mark: 'line-dash' },
        { key: 'band', label: 'P25–P75 range', mark: 'band' },
        ...(showBaseline ? [{ key: 'base', label: 'Baseline · recent median', mark: 'line-muted' as const }] : []),
      ]} />
      <svg width={w} height={height} role="img" aria-label={`Income history for ${H} weeks and a ${forecast.length}-week forecast with P25 to P75 range.`}>
        <rect x={todayX} y={m.t - 26} width={zoneW1} height={ph + 26} className="c-zone1" />
        <rect x={todayX + zoneW1} y={m.t - 26} width={zoneW2} height={ph + 26} className="c-zone2" />
        {zoneW1 > 70 && <text x={todayX + 8} y={m.t - 12} className="c-zone-label">1–4 wks · Actionable</text>}
        {zoneW2 > 120 && <text x={todayX + zoneW1 + 8} y={m.t - 12} className="c-zone-label">5–12 wks · Higher uncertainty</text>}
        {ticks.map((v) => (
          <g key={v}>
            <line x1={m.l} x2={w - m.r} y1={y(v)} y2={y(v)} className="c-grid" />
            <text x={m.l - 8} y={y(v) + 4} textAnchor="end" className="c-tick">{compact(v)}</text>
          </g>
        ))}
        <line x1={todayX} x2={todayX} y1={m.t - 26} y2={m.t + ph} className="c-today" />
        <text x={todayX - 6} y={m.t - 12} textAnchor="end" className="c-today-label">Today</text>
        <path d={bandPath} className="c-band" />
        {showBaseline && (
          <g>
            <line x1={x(H)} x2={x(n - 1)} y1={y(forecast[0].baseline)} y2={y(forecast[0].baseline)} className="c-baseline" />
            <text x={x(n - 1) + 8} y={labB} className="c-endlabel">Baseline</text>
          </g>
        )}
        <path d={obs} className="c-line" />
        <path d={p50} className="c-line c-line--dash" />
        <circle cx={x(H - 1)} cy={y(last.value)} r={4} className="c-dot" />
        <text x={x(n - 1) + 8} y={showBaseline ? labP : yP + 4} className="c-endlabel">P50</text>
        {history.map((h, i) => i % every === 0 && <text key={'x' + i} x={x(i)} y={height - 8} textAnchor="middle" className="c-tick">{formatDate(h.weekStart, { lang: l, short: true })}</text>)}
        {forecast.map((f, i) => (H + i) % every === 0 && <text key={'f' + i} x={x(H + i)} y={height - 8} textAnchor="middle" className="c-tick">{formatDate(f.weekStart, { lang: l, short: true })}</text>)}
        {hover != null && <line x1={x(hover)} x2={x(hover)} y1={m.t} y2={m.t + ph} className="c-cross" />}
        {Array.from({ length: n }, (_, i) => (
          <rect key={i} x={m.l + i * band} y={m.t} width={band} height={ph} fill="transparent" onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} />
        ))}
      </svg>
      {hv && (
        <Tip x={x(hover!)} w={w}>
          {hv.kind === 'obs' ? (
            <><b>{weekOf(hv.h.weekStart, l)}</b><span>Observed <em>{formatBDT(hv.h.value, { lang: l })}</em></span></>
          ) : (
            <><b>{weekOf(hv.f.weekStart, l)} · week {hv.f.horizon}</b>
              <span>P75 <em>{formatBDT(hv.f.p75, { lang: l })}</em></span>
              <span>P50 <em>{formatBDT(hv.f.p50, { lang: l })}</em></span>
              <span>P25 <em>{formatBDT(hv.f.p25, { lang: l })}</em></span>
              {showBaseline && <span className="cl-tip__net">Baseline <em>{formatBDT(hv.f.baseline, { lang: l })}</em></span>}
            </>
          )}
        </Tip>
      )}
      <TableView caption="Income forecast" head={['Week', 'P25', 'P50', 'P75']} rows={forecast.map((f) => [formatDate(f.weekStart, { short: true }), formatBDT(f.p25), formatBDT(f.p50), formatBDT(f.p75)])} />
    </div>
  );
}

// ---------------- AffordabilityWaterfall ----------------
export interface AffordabilityWaterfallProps {
  steps: WaterfallStep[];
  onOpen?: (s: WaterfallStep) => void;
  activeKey?: string;
  lang?: Lang;
}
/** From conservative income down to the recommended maximum instalment. Every value is a TracedFigure. */
export function AffordabilityWaterfall({ steps, onOpen, activeKey, lang }: AffordabilityWaterfallProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  let cum = 0, max = 0;
  const rows = steps.map((s) => {
    let from = 0, to = 0;
    if (s.kind === 'start') { from = 0; to = s.value; cum = s.value; }
    else if (s.kind === 'plus') { from = cum; to = cum + s.value; cum = to; }
    else if (s.kind === 'minus') { from = cum + s.value; to = cum; cum += s.value; }
    else { from = 0; to = s.value; }
    if (s.kind === 'start' || s.kind === 'plus') max = Math.max(max, cum);
    return { s, from, to };
  });
  const p = (v: number) => `${(v / max) * 100}%`;
  return (
    <div className="cl-wf" role="list">
      {rows.map(({ s, from, to }) => (
        <div key={s.key} role="listitem" className={cx('cl-wf__row', `is-${s.kind}`, activeKey === s.key && 'is-active')}>
          <div className="cl-wf__label">
            <span className={cx(l === 'bn' && 'cl-bn')}>{s.kind === 'minus' ? '− ' : s.kind === 'plus' ? '+ ' : ''}{l === 'bn' ? s.labelBn : s.label}</span>
            {s.note && <span className="cl-wf__note">{s.note}</span>}
          </div>
          <div className="cl-wf__track" aria-hidden>
            <span className={cx('cl-wf__bar', `is-${s.kind}`)} style={{ left: p(from), width: p(to - from) }} />
          </div>
          <div className="cl-wf__value">
            <TracedFigure value={s.value} provenance={s.provenance} label={s.label} size={s.kind === 'result' ? 'lg' : 'md'} signed={s.kind === 'minus' || s.kind === 'plus'} lang={l}
              active={activeKey === s.key} onOpen={() => onOpen?.(s)} />
          </div>
        </div>
      ))}
    </div>
  );
}

// ---------------- ScheduleCompare ----------------
export interface ScheduleCompareProps {
  weeks: ScheduleWeek[];
  show?: 'both' | 'rigid' | 'fitted';
  height?: number;
  lang?: Lang;
}
/** Rigid vs fitted instalments per week against the P25 capacity line; weeks above capacity are repayment-pressure weeks. */
export function ScheduleCompare({ weeks, show = 'both', height = 260, lang }: ScheduleCompareProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const [ref, w] = useWidth<HTMLDivElement>(720);
  const [hover, setHover] = React.useState<number | null>(null);
  const m = { l: 52, r: 12, t: 22, b: 26 };
  const pw = w - m.l - m.r, ph = height - m.t - m.b;
  const ticks = niceTicks(Math.max(...weeks.flatMap((x) => [x.rigid, x.fitted, x.capacityP25])), 4);
  const top = ticks[ticks.length - 1];
  const y = (v: number) => m.t + ((top - v) / top) * ph;
  const band = pw / weeks.length;
  const series = show === 'both' ? (['rigid', 'fitted'] as const) : ([show] as const);
  const bw = Math.min(show === 'both' ? 12 : 24, band * (show === 'both' ? 0.3 : 0.5));
  const gap = 2;
  const groupW = series.length * bw + (series.length - 1) * gap;
  const pressure = (s: 'rigid' | 'fitted') => weeks.filter((x) => x[s] > x.capacityP25).length;
  const cap = weeks.map((x, i) => `${i ? 'L' : 'M'}${m.l + i * band + 2},${y(x.capacityP25)} H${m.l + (i + 1) * band - 2}`).join(' ');
  const every = Math.ceil(46 / band);
  return (
    <div className="cl-chart" ref={ref}>
      <ChartLegend items={[
        ...(show !== 'fitted' ? [{ key: 'r', label: `Rigid · ${pressure('rigid')} pressure weeks`, mark: 'bar-out' as const }] : []),
        ...(show !== 'rigid' ? [{ key: 'f', label: `Fitted · ${pressure('fitted')} pressure week${pressure('fitted') === 1 ? '' : 's'}`, mark: 'bar-in' as const }] : []),
        { key: 'c', label: 'Capacity (P25)', mark: 'line' },
        { key: 'p', label: 'Repayment-pressure week', mark: 'pressure' },
      ]} />
      <svg width={w} height={height} role="img" aria-label={`Schedule comparison over ${weeks.length} weeks.`}>
        {ticks.map((v) => (
          <g key={v}>
            <line x1={m.l} x2={w - m.r} y1={y(v)} y2={y(v)} className={v === 0 ? 'c-zero' : 'c-grid'} />
            <text x={m.l - 8} y={y(v) + 4} textAnchor="end" className="c-tick">{v === 0 ? '0' : v.toLocaleString('en-IN')}</text>
          </g>
        ))}
        {hover != null && <rect x={m.l + hover * band} y={m.t} width={band} height={ph} className="c-hover" />}
        {weeks.map((wk, i) => {
          const gx = m.l + i * band + (band - groupW) / 2;
          return series.map((s, si) => {
            const bx = gx + si * (bw + gap);
            const v = wk[s];
            const pr = v > wk.capacityP25;
            return (
              <g key={s + i}>
                <path d={barPath(bx, bw, y(0), y(v))} className={s === 'rigid' ? 'c-out' : 'c-in'} />
                {pr && <path d={`M${bx + bw / 2},${y(v) - 12} l5,8 h-10 z`} className="c-pressure" />}
              </g>
            );
          });
        })}
        <path d={cap} className="c-cap" />
        {weeks.map((wk, i) => i % every === 0 && <text key={'x' + i} x={m.l + i * band + band / 2} y={height - 8} textAnchor="middle" className="c-tick">{formatDate(wk.weekStart, { lang: l, short: true })}</text>)}
        {weeks.map((_, i) => <rect key={'h' + i} x={m.l + i * band} y={m.t} width={band} height={ph} fill="transparent" onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} />)}
      </svg>
      {hover != null && (
        <Tip x={m.l + hover * band + band / 2} w={w}>
          <b>{weekOf(weeks[hover].weekStart, l)}</b>
          {show !== 'fitted' && <span><i className="cl-legend__mark is-bar-out" />Rigid <em>{formatBDT(weeks[hover].rigid)}</em>{weeks[hover].rigid > weeks[hover].capacityP25 && ' · pressure'}</span>}
          {show !== 'rigid' && <span><i className="cl-legend__mark is-bar-in" />Fitted <em>{formatBDT(weeks[hover].fitted)}</em>{weeks[hover].fitted > weeks[hover].capacityP25 && ' · pressure'}</span>}
          <span className="cl-tip__net">Capacity P25 <em>{formatBDT(weeks[hover].capacityP25)}</em></span>
        </Tip>
      )}
      <TableView caption="Schedule by week" head={['Week', 'Rigid', 'Fitted', 'Capacity P25']} rows={weeks.map((x) => [formatDate(x.weekStart, { short: true }), formatBDT(x.rigid), formatBDT(x.fitted), formatBDT(x.capacityP25)])} />
    </div>
  );
}

// ---------------- CalibrationChart ----------------
export interface CalibrationChartProps {
  rows: { quantile: string; target: number; observed: number }[];
  /** True until the Dec 19–20 evaluation: dots are drawn hollow and the values are labelled illustrative. */
  illustrative?: boolean;
}
/** For each quantile: target coverage (tick) vs observed coverage on held-out weeks (dot). */
export function CalibrationChart({ rows, illustrative }: CalibrationChartProps) {
  return (
    <div className={cx('cl-calib', illustrative && 'is-illustrative')}>
      <ChartLegend items={[{ key: 't', label: 'Target coverage', mark: 'line' }, { key: 'o', label: illustrative ? 'Observed (illustrative)' : 'Observed on held-out weeks', mark: 'dot' }]} />
      {rows.map((r) => (
        <div key={r.quantile} className="cl-calib__row">
          <span className="cl-calib__q">{r.quantile}</span>
          <div className="cl-calib__track" role="img" aria-label={`${r.quantile}: actual income above it in ${r.observed}% of weeks, target ${r.target}%`}>
            {[0, 25, 50, 75, 100].map((t) => <span key={t} className="cl-calib__grid" style={{ left: `${t}%` }} />)}
            <span className="cl-calib__target" style={{ left: `${r.target}%` }} />
            <span className="cl-calib__dot" style={{ left: `${r.observed}%` }} />
          </div>
          <span className="cl-calib__val">{r.observed}% <small>target {r.target}%</small></span>
        </div>
      ))}
      <div className="cl-calib__axis"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
      <p className="cl-calib__note">Share of held-out weeks in which actual income was above each quantile.{illustrative ? ' Values are illustrative until evaluation runs on Dec 19–20.' : ''}</p>
    </div>
  );
}

export { ProvenanceTag };
