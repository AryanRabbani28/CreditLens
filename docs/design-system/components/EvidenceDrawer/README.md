# EvidenceDrawer

Side sheet listing every source behind a figure, grouped by kind (statement rows, ledger entries, declarations, model output, corrections), with the viewer for the selected source.

**Provide:** `label`, `value`, `provenance`, `provenanceSource`, `sources` (`{id, kind, title, meta, amount?, n?}`), `children` (StatementPageViewer or LedgerPhotoViewer), `onClose`; `inline` for the docked desktop layout.

- Desktop: 440px sheet on the right (`radius-xl`, `shadow-raised`); below 768px: full-screen sheet. Escape closes it.
- Numbered sources (1, 2, 3) match the numbered boxes on the page.
- Model outputs list their inputs (each traceable), assumptions, model id, version and quantile.
