# Open Food Facts fixtures (SPEC-01 §12.2)

Full OFF API v2 responses for `GET /api/v2/product/{barcode}?fields=...`.
Captured from the staging server `world.openfoodfacts.net` on 2026-10-28 (AC-12.2).

Data © Open Food Facts contributors, licensed under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). These files are not covered by the project's MIT licence.

| File | Origin |
|---|---|
| `found_contains.json` | Real staging response for `3017624010701`, trimmed. Edited: `brands` (staging had `"Ferrero, test"`), `allergens_tags`/`traces_tags` (staging had been edited by testers; set to the spec's milk/nuts/soybeans) and image host `.net` → `.org` (production host). `ingredients_analysis_tags` added from the production response of 2026-11-09 (both statuses unknown). |
| `found_traces.json` | Synthetic. |
| `found_incomplete.json` | Real staging response for `4006381333931` (name only, Nutri-Score `unknown`); image host `.net` → `.org`. |
| `found_unknown_tags.json` | Synthetic. |
| `not_found.json` | Real staging body for `00012345600012` (served with HTTP 404). |
