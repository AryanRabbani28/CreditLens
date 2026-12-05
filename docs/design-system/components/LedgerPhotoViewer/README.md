# LedgerPhotoViewer

The halkhata photo with numbered markers at normalised (0–1) coordinates, zoom and rotate; entries stay Declared.

**Provide:** `entries` (LedgerEntry[] with `marker {x, y}`), `photoUrl` (the team's own photo), optional `activeId`, `onSelect`.

- Without `photoUrl` it draws a placeholder labelled "AI-generated placeholder" (the rulebook requires the label). Replace it with a photo of a ledger page the team writes.
- The caption always says: "A photo shows what was written, not that it is true."
- In the entry form (split screen), tapping the photo stores a marker; clicking an entry highlights its marker.
