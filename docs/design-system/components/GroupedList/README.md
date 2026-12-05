# GroupedList

Apple inset grouped list: sections with an uppercase header, rounded rows and an optional footer.

**Provide:** `sections` of `{id, header?, footer?, rows}`; each row `{id, title, subtitle?, leading?, value?, accessory?: 'chevron' | 'check', selected?, onClick?}`.

- Use for assumptions, settings, the Passport field picker (`accessory: 'check'`), access logs, phone navigation.
- Rows with `onClick` become buttons; checks expose `aria-pressed`.
- Footers carry the honest caveat: "Estimates, not guarantees. The officer decides."

