# Architecture

## Overview

```
Browser (HTML + CSS + compiled TypeScript modules)
   │  HTTPS, session cookie (HttpOnly, SameSite=Lax, Secure in production), CSRF token
   ▼
Flask app (wsgi.py → app.create_app)
   ├─ routes/        HTTP layer: forms, pages, JSON API; every private route uses @login_required
   ├─ services/      business rules; every query is scoped by owner_id
   ├─ ml/engine.py   NumPy inference + exact linear SHAP from model_params.json
   ├─ security.py    CSRF check on every non-GET request, rate limits, security headers
   └─ db.py          SQLite (one connection per request), versioned migrations
   ▼
SQLite file on persistent disk (instance/eduguard.sqlite3)
```

## Key decisions

| Decision | Why |
|---|---|
| **Server-rendered Flask + small TypeScript modules** | The ML model is Python, the hosting is free Python hosting, and pages work without heavy JavaScript. No front-end framework or CDN scripts, so a strict Content-Security-Policy (`script-src 'self'`) is possible. |
| **SQLite on PythonAnywhere's persistent disk** | Zero cost, no card, data survives restarts. Render's free plan wipes local files on restart and deletes free Postgres databases, so it was rejected. |
| **Model exported to JSON instead of loading the pickle** | Pickles are version-locked and unsafe to load. JSON parameters need only NumPy and are verified against the original pipeline (max difference about 4e-16). |
| **Exact linear SHAP computed in the app** | For Logistic Regression, SHAP with an independent masker equals `coef × (x − background_mean)`. The same formula as `shap.LinearExplainer`, without the heavy `shap`/`numba` dependency. |
| **Recovery codes instead of e-mail reset** | Free hosting blocks most outbound connections; recovery codes are a real, secure alternative (stored hashed, rotated after use). |
| **Random public IDs in URLs** | Assessment and batch URLs use random tokens (`secrets.token_urlsafe`), and every lookup also filters by `owner_id`, so guessing IDs gives 404. |
| **Admins see totals only** | Student records stay private to the advisor who created them, even from administrators (enforced in SQL). |

## Request flow: new assessment

1. `GET /assessments/new` renders the 3-step wizard (labels from `ml/labels.py` in the active language).
2. The browser validates each step (`static/ts/wizard.ts`), then posts the form with the CSRF token.
3. `services/inputs.validate` re-checks every value on the server (types, ranges, dataset consistency rules).
4. `services/assessments.create` → `ml/engine.predict` (engineered features → vector → softmax → band → SHAP) → rows inserted in one transaction → audit entry.
5. Redirect to `/assessments/<public_id>`; the page shows the gauge, probabilities, factors, suggestions, what-if, case follow-up and history.

## Batch files (CSV and Excel)

- `services/csv_io.py` parses CSV (`parse_upload`) and Excel (`parse_xlsx`, openpyxl read-only, cached values only, so formulas and macros are never run) through one shared row parser: same 1 MB / 500-row limits, same validation, same errors.
- `services/category_lookup.py` converts option names (English or Bangla) or codes into dataset codes. Option names are unique within each column (unit-tested), so every name maps to exactly one code. Unknown values get "Did you mean" suggestions.
- `services/xlsx_template.py` builds the Excel template: a Students sheet with dropdowns (list validation referencing a hidden Lists sheet, because inline lists are limited to 255 characters), number range checks, a How to use sheet and a Code guide sheet.

## Internationalisation

- `app/translations/en.json` and `bn.json` hold every interface string (same keys; a unit test enforces parity and that every template key exists).
- The language is chosen from the user's profile, otherwise a `lang` cookie, otherwise the browser's `Accept-Language`.
- Numbers, percentages and dates are shown with Bangla digits in Bangla mode, on the server (`num`, `pct`) and in the browser (`util.ts`).
- Category labels (courses, qualifications, occupations) have both languages in `ml/labels.py`; stored records keep numeric codes.

## Front-end modules (`app/static/ts`)

| Module | Responsibility |
|---|---|
| `main.ts` | Initialises only the widgets present on the page; one failing widget cannot break others |
| `ui.ts` | Navigation, menus, theme switching, reveal animations, confirm dialogs, busy states |
| `wizard.ts` | Step navigation, client-side validation, derived-feature preview |
| `charts.ts` | Risk gauge and band donut (SVG) |
| `whatif.ts` | Debounced calls to `/api/predict` |
| `actions.ts` | Support-plan actions (add / complete / remove) |
| `cohort3d.ts` | Canvas 3D scatter: drag/keyboard rotation, hover tooltips, highlight, lazy start, reduced-motion handling |

Compile with `tsc -p tsconfig.json`; the compiled JS is committed so the server needs no Node.js.

## Accessibility

Semantic landmarks and headings, a skip link, labels for every control (checked by an end-to-end test), visible focus rings, `aria-live` regions for toasts and simulations, risk shown with text and icons (not colour alone), keyboard-operable 3D map, and `prefers-reduced-motion` support.
