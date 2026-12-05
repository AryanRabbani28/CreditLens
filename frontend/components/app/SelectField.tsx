'use client';
import * as React from 'react';
import { cx } from '@/components/creditlens/util';

/** Native select styled like TextField. */
export function SelectField({ label, children, className, ...rest }: { label: React.ReactNode } & React.SelectHTMLAttributes<HTMLSelectElement>) {
  const id = React.useId();
  return (
    <div className={cx('cl-field', 'cl-field--md', className)}>
      <label htmlFor={id} className="cl-field__label">{label}</label>
      <div className="cl-field__box"><select id={id} {...rest}>{children}</select></div>
    </div>
  );
}
