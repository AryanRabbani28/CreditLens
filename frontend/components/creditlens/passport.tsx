'use client';
// Passport: QRCode, ShareCard.
import * as React from 'react';
import qrcode from 'qrcode-generator';
import { Copy, Printer, Ban, Eye, Clock } from 'lucide-react';
import { cx, formatDateTime, formatNumber, Lang, useLang } from './util';
import { Button } from './core';

export interface QRCodeProps { value: string; size?: number; /** Accessible label. */ label?: string }
/** A real, scannable QR code (qrcode-generator, error level M). The app uses qrcode.react with the same size rules. */
export function QRCode({ value, size = 200, label = 'QR code for the shared Passport link' }: QRCodeProps) {
  const { path, n } = React.useMemo(() => {
    const qr = qrcode(0, 'M');
    qr.addData(value);
    qr.make();
    const count = qr.getModuleCount();
    let d = '';
    for (let r = 0; r < count; r++) for (let c = 0; c < count; c++) if (qr.isDark(r, c)) d += `M${c + 4},${r + 4}h1v1h-1z`;
    return { path: d, n: count + 8 };
  }, [value]);
  return (
    <svg width={size} height={size} viewBox={`0 0 ${n} ${n}`} role="img" aria-label={label} className="cl-qr" shapeRendering="crispEdges">
      <rect width={n} height={n} fill="#ffffff" />
      <path d={path} fill="#0b1a22" />
    </svg>
  );
}

export interface ShareCardProps {
  url: string;
  fields: string[];
  expiresAt: string;
  views: number;
  state?: 'active' | 'revoked' | 'expired';
  onCopy?: () => void;
  onPrint?: () => void;
  onRevoke?: () => void;
  /** Replaces the default Revoke button (e.g. a button with an undo window). */
  revokeButton?: React.ReactNode;
  lang?: Lang;
  qrSize?: number;
}
/** A live Passport share: large QR, short link, what is shared, expiry, views and Revoke. */
export function ShareCard({ url, fields, expiresAt, views, state = 'active', onCopy, onPrint, onRevoke, revokeButton, lang, qrSize = 220 }: ShareCardProps) {
  const ctxLang = useLang(); const l = lang ?? ctxLang;
  const bn = l === 'bn';
  const short = url.replace(/^https?:\/\//, '');
  return (
    <article className={cx('cl-share', `is-${state}`)}>
      <div className="cl-share__qr">
        <QRCode value={url} size={qrSize} />
        {state !== 'active' && <div className="cl-share__void"><Ban size={28} strokeWidth={2} /><span>{state === 'revoked' ? (bn ? 'প্রত্যাহার করা হয়েছে' : 'Access revoked') : bn ? 'মেয়াদ শেষ' : 'Link expired'}</span></div>}
      </div>
      <div className="cl-share__link cl-mono">{short}</div>
      <div className="cl-share__meta">
        <span><Clock size={13} strokeWidth={2} aria-hidden />{bn ? 'মেয়াদ' : 'Expires'} {formatDateTime(expiresAt, l)}</span>
        <span><Eye size={13} strokeWidth={2} aria-hidden />{formatNumber(views, l)} {bn ? 'বার দেখা হয়েছে' : views === 1 ? 'view' : 'views'}</span>
      </div>
      <ul className="cl-share__fields">{fields.map((f) => <li key={f} className={cx(bn && 'cl-bn')}>{f}</li>)}</ul>
      <div className="cl-share__actions">
        <Button variant="gray" icon={Copy} onClick={onCopy} disabled={state !== 'active'}>{bn ? 'লিংক কপি' : 'Copy link'}</Button>
        <Button variant="gray" icon={Printer} onClick={onPrint}>{bn ? 'প্রিন্ট' : 'Print'}</Button>
        {revokeButton ?? <Button variant="destructive" icon={Ban} onClick={onRevoke} disabled={state !== 'active'}>{bn ? 'প্রত্যাহার' : 'Revoke'}</Button>}
      </div>
      <p className={cx('cl-share__note', bn && 'cl-bn')}>{bn ? 'প্রত্যাহার করলে আর কেউ দেখতে পারবে না। আগে ডাউনলোড করা কপি ফেরত আনা যায় না।' : 'Revoking stops future access. Copies already downloaded cannot be recalled.'}</p>
    </article>
  );
}
