# ForecastFan

Observed income, a Today rule, then the P25–P75 band with the dashed P50 line; horizon zones say how far to trust each week.

**Provide:** `history` (`{weekStart, value}`), `forecast` (ForecastPoint[] with p25, p50, p75, baseline), `showBaseline`, `height`.

- Zones: weeks 1–4 "Actionable", 5–12 "Higher uncertainty". Weeks 13–52 never appear as week-by-week predictions.
- The baseline toggle shows the model is compared against something (recent median or seasonal naive).
- No forecast is drawn as observed: dashed P50, translucent band.
