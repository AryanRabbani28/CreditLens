# TracedFigure

Every number that comes from data renders through this: value, provenance dot and a dotted underline; activating it opens the evidence drawer.

**Provide:** `value`, `unit` (`BDT` · `weeks` · `percent` · `count`), `provenance`, `label` (what the number is, for screen readers and the drawer title), `onOpen`, optional `size`, `signed`, `corrected`, `active`.

- The dot shape follows provenance: filled (observed), ring (declared), dashed ring (inferred), half-filled (forecast).
- `active` marks the figure whose evidence is open.
- Sizes: `xl` for stat tiles and the single hero figure per view, `lg` for totals, `md` in rows and tables.
- Don't render a data number as plain text on officer screens. Formatting goes through `formatBDT` (en-IN lakh grouping, bn-BD digits).
