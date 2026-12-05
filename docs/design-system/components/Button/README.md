# Button

Apple-style push button in five variants; `filled` is the one primary action per view.

**Provide:** `children` (verb-first label, sentence case: "Confirm duplicate"), optional `variant`, `size`, `icon` (a lucide-react icon), `onClick`.

- `filled` (brand) at most once per view, for the thing the screen is for: Approve, Create link, Add new week.
- `tinted` for secondary emphasis, `gray` for neutral choices (Not a duplicate, Back), `plain` for low-weight actions (Skip, Undo), `destructive` for Decline and Revoke.
- Sizes: `sm` inside cards and toolbars, `md` default, `lg` on phones (44px touch target).
- Don't: put two filled buttons side by side; use icons without a label except in tight toolbars (then pass `aria-label`).

Next.js: shadcn `Button` with variants mapped to these classes or to Tailwind `bg-brand text-on-brand rounded-md h-9 px-4 font-semibold`.
