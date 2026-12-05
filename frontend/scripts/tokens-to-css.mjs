#!/usr/bin/env node
// Compile project/tokens.json into CSS custom properties for the Next.js app.
// Usage: node tools/tokens-to-css.mjs tokens.json > frontend/app/tokens.css
// Output mirrors the design-system page: light on :root, dark on [data-theme="dark"] and prefers-color-scheme,
// spacing/radius/size/blur on :root, one class per type style, @font-face per font.
import fs from 'fs';
const t = JSON.parse(fs.readFileSync(process.argv[2] || 'tokens.json', 'utf8'));
const themes = t.color.themes.map((x) => x.id);
const first = themes[0];
const val = (v, th) => {
  const raw = typeof v === 'string' ? v : v[th] ?? v[first];
  const m = /^\{(.+)\}$/.exec(raw || '');
  return m ? `var(--${m[1]})` : raw;
};
const themed = [...t.color.tokens, ...(t.shadow?.tokens || [])];
const out = [`/* ${t.name} — generated from tokens.json */`];
for (const f of t.type.fonts || []) {
  out.push(`@font-face { font-family: "${f.family}"; src: url("/fonts/${f.file.split('/').pop()}") format("woff2"); font-weight: ${f.weight}; font-style: ${f.style || 'normal'}; font-display: swap;${f.unicodeRange ? ` unicode-range: ${f.unicodeRange};` : ''} }`);
}
themes.forEach((th, i) => {
  const sel = i === 0 ? `:root, [data-theme="${th}"]` : `[data-theme="${th}"]`;
  out.push(`${sel} {\n${themed.map((x) => `  --${x.name}: ${val(x.value, th)};`).join('\n')}\n}`);
  if (i > 0) out.push(`@media (prefers-color-scheme: ${th}) { :root:not([data-theme]) {\n${themed.map((x) => `  --${x.name}: ${val(x.value, th)};`).join('\n')}\n} }`);
});
const flat = Object.entries(t).filter(([k, v]) => !['name', 'version', 'color', 'type', 'shadow'].includes(k) && v && Array.isArray(v.tokens)).flatMap(([, v]) => v.tokens);
out.push(`:root {\n${flat.map((x) => `  --${x.name}: ${x.value};`).join('\n')}\n${Object.entries(t.type.families).map(([k, v]) => `  --font-${k}: ${v};`).join('\n')}\n}`);
for (const g of t.type.groups) for (const s of g.styles) {
  const fam = s.family || g.family;
  out.push(`.${s.name} { font-family: var(--font-${fam}); font-size: ${s.fontSize}; line-height: ${s.lineHeight}; font-weight: ${s.fontWeight};${s.letterSpacing ? ` letter-spacing: ${s.letterSpacing};` : ''}${s.name === 'section-label' ? ' text-transform: uppercase;' : ''} }`);
}
process.stdout.write(out.join('\n') + '\n');
