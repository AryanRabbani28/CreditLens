'use client';
import * as React from 'react';
import { Button, TextField } from '@/components/creditlens/core';
import { Banner } from '@/components/creditlens/feedback';
import { T } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { policyDefaults } from '@/lib/mock';

type F = keyof typeof policyDefaults;
const FIELDS: { k: F; label: string; suffix: string }[] = [
  { k: 'capPct', label: 'Policy cap', suffix: '% of income' },
  { k: 'bufferPct', label: 'Safety buffer', suffix: '% of income' },
  { k: 'minInstalment', label: 'Minimum instalment', suffix: 'BDT' },
  { k: 'maxInstalment', label: 'Maximum instalment', suffix: 'BDT' },
  { k: 'maxShiftPct', label: 'Maximum weekly shift', suffix: '%' },
  { k: 'tenorMin', label: 'Shortest tenor', suffix: 'weeks' },
  { k: 'tenorMax', label: 'Longest tenor', suffix: 'weeks' },
];

export default function Policy() {
  const [v, setV] = React.useState(policyDefaults);
  const [saved, setSaved] = React.useState(false);
  const err: Partial<Record<F, string>> = {};
  for (const { k } of FIELDS) {
    const n = Number(v[k]);
    if (v[k].trim() === '' || !Number.isFinite(n)) err[k] = 'Enter a number.';
    else if (n < 0) err[k] = 'Cannot be negative.';
  }
  if (!err.minInstalment && !err.maxInstalment && Number(v.minInstalment) > Number(v.maxInstalment)) err.minInstalment = 'Minimum cannot be above the maximum.';
  if (!err.tenorMin && !err.tenorMax && Number(v.tenorMin) > Number(v.tenorMax)) err.tenorMin = 'Shortest tenor cannot be above the longest.';
  const invalid = Object.keys(err).length > 0;
  return (
    <>
      <div className="cl-pagehead">
        <div>
          <h1 className="large-title"><T>Lender policy</T></h1>
          <p className="cl-pagehead__sub">Limits that shape every recommendation</p>
        </div>
      </div>
      <Card title="Policy default-1" subtitle="Applies to new assessments from now; existing assessments keep the policy they were made under.">
        <form className="app-form" onSubmit={(e) => { e.preventDefault(); if (!invalid) setSaved(true); }}>
          <div className="cl-grid cl-grid--4">
            {FIELDS.map(({ k, label, suffix }) => (
              <TextField key={k} label={label} suffix={suffix} inputMode="decimal" value={v[k]} error={err[k]}
                onChange={(e) => { setV({ ...v, [k]: e.target.value }); setSaved(false); }} />
            ))}
          </div>
          <div><Button type="submit" variant="filled" disabled={invalid}>Save policy</Button></div>
          {saved && <Banner tone="positive" title="Saved for this session">Nothing is stored. Reloading the page restores the defaults.</Banner>}
        </form>
      </Card>
    </>
  );
}
