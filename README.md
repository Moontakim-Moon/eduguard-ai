# EduGuard AI

**An explainable early-warning web application for student dropout risk.**
EduGuard AI helps student advisors estimate each student's dropout risk after the first semester, see *why* the model gave that estimate, and plan and track support. Every decision stays with a human advisor.

🌐 **Live Demo:** [EduGuard AI.com](https://moontakimmoon.pythonanywhere.com/)

This is the "Working application" milestone of the EduGuard AI machine-learning course project. It uses the final model from the project notebooks (tuned multinomial Logistic Regression, Stage B, 23 features, sensitive attributes removed).

| | |
|---|---|
| **Live App** | [EduGuard AI.com](https://moontakimmoon.pythonanywhere.com/) |
| Languages | English and বাংলা (complete interface) |
| Themes | Light, dark and system |
| Hosting | PythonAnywhere free plan (see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)) |
| Stack | Python 3.10+, Flask, SQLite, NumPy, openpyxl, TypeScript (no front-end framework) |
| Cost | Zero: open-source libraries and a free hosting plan, no card needed |

---

## Features

**For advisors**
- **Guided 3-step assessment** (enrollment and background → finances → first semester) with live validation and a preview of the engineered features.
- **Risk result:** Dropout probability gauge, Low/Medium/High band, all three outcome probabilities.
- **"Why this estimate?"**: exact SHAP contributions for the student, in plain language with the student's own values.
- **Suggested support**: the rule table from the proposal (academic support, engagement follow-up, financial referral, record check). Rules never use personal characteristics.
- **What-if simulator**: move sliders (units approved, grade, fees, scholarship…) and see the simulated estimate. Nothing is saved.
- **Case follow-up**: status workflow (New → In review → Support planned → Closed), notes, action plans with due dates, and a risk timeline for the same student reference.
- **Batch screening**: upload a CSV or Excel (.xlsx) file of up to 500 students and get a ranked list, with per-row error reports and a CSV export.
  - Option columns (course, application mode, qualifications, occupations, yes/no) accept the **option name in English or Bangla, or its code**. Matching ignores upper/lower case, extra spaces and dash styles.
  - **Excel template with dropdown lists** for every option column, range checks on number columns, an instructions sheet and a code-guide sheet.
  - **Code guide** page (`/batches/code-guide`) and CSV listing every option with its code, English and Bangla name.
  - **Helpful errors**, for example *"Course: 'Nurse' is not a valid option. Did you mean: Nursing, Veterinary Nursing?"*
- **3D cohort map**: rotate a 3D view of 664 validation students (approval ratio × grade × predicted risk, coloured by actual outcome) and see where a student sits.
- **Dashboard**: KPIs, "needs attention first" list, band donut, weekly chart, upcoming actions, recent activity.
- **Search, filter, sort, paginate and export** your cases.
- **Profile**: language, theme, password change, recovery code, JSON data export, account deletion.

**For administrators**
- Account list with search, enable/disable, role changes, system totals and an **audit log**.
- Admins **cannot** see other advisors' student records (privacy by design, enforced on the server).

**Model card** (`/about`): metrics, how the bands are set, how explanations work, limitations, privacy and sources.

---

## Quick start (local)

Prerequisites: **Python 3.10 or newer** and Git. Node.js is only needed if you change the TypeScript.

```bash
git clone https://github.com/Moontakim-Moon/eduguard-ai.git
cd eduguard-ai
python -m venv .venv
# Windows:  .venv\Scripts\activate        macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # macOS/Linux: cp .env.example .env
# Edit .env and set SECRET_KEY (python -c "import secrets; print(secrets.token_hex(32))")
flask --app wsgi init-db
flask --app wsgi run
```

Open <http://127.0.0.1:5000>, create an account, and save the recovery code shown once.

Make your account an administrator (optional):

```bash
flask --app wsgi set-role you@example.com admin
```

To try batch screening, download the Excel template (with dropdowns) or the sample file (25 students from the public validation set) from the batch page.

---

## Tests and checks

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium          # once, for the browser tests

python -m pytest tests/unit tests/integration   # 105 tests: model, validation, i18n, CSV/Excel, auth, isolation, admin
python -m pytest tests/e2e                      # 7 browser tests: full journey, two-user isolation, batch (CSV + Excel), mobile, a11y
python -m mypy app --ignore-missing-imports     # type check
tsc -p tsconfig.json                            # TypeScript strict compile (needs: npm install -g typescript)
```

`tests/unit/test_engine.py` checks that the web app reproduces the trained scikit-learn pipeline's probabilities to within 1e-9.

---

## How the model gets into the app

The notebooks save `final_model.joblib`. The web app does **not** load that pickle at runtime: pickles are tied to one scikit-learn version and are unsafe to load from untrusted sources. Instead,

```bash
python scripts/export_model.py
```

reads `source_artifacts/final_model.joblib` and writes every learned parameter (encoder categories, scaler statistics, coefficients, SHAP background mean, risk thresholds) to `app/ml/model_params.json`. It also verifies the predictions against the original pipeline. The app then needs only NumPy. Re-run the script if you retrain the model.

---

## Project structure

```
eduguard-ai/
├── app/
│   ├── __init__.py          app factory, hooks, error pages, CLI commands
│   ├── config.py            settings from environment / .env
│   ├── db.py                SQLite connection + migration runner
│   ├── security.py          sessions, CSRF, rate limits, security headers
│   ├── i18n.py              English/Bangla translation helpers
│   ├── migrations/          versioned SQL schema
│   ├── ml/                  engine.py (inference + SHAP), suggestions.py, labels.py, model_params.json, cohort.json
│   ├── services/            business logic: users, assessments/batches/actions, CSV/Excel import (csv_io, xlsx_template,
│   │                        category_lookup), input validation, audit
│   ├── routes/              main, auth, assessments, batches, api, profile, admin
│   ├── templates/           Jinja templates (layout, pages, auth, admin, errors)
│   ├── translations/        en.json, bn.json (661 keys each)
│   └── static/              css/app.css, ts/*.ts (source), js/*.js (compiled), img/, sample_students.csv
├── scripts/                 export_model.py, backup_db.py, pythonanywhere_wsgi.py
├── source_artifacts/        final model + train/validation data from the notebooks (no test set)
├── tests/                   unit/, integration/, e2e/
├── docs/                    ARCHITECTURE, DATA_MODEL, DEPLOYMENT, REQUIREMENTS_CHECKLIST, TEST_REPORT
├── wsgi.py                  WSGI entry point
├── requirements.txt / requirements-dev.txt / tsconfig.json / .env.example
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATA_MODEL.md](docs/DATA_MODEL.md).

---

## Environment variables

| Name | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | Yes in production | Signs session cookies. Long random string. |
| `EDUGUARD_ENV` | No | `production` enables HTTPS-only cookies and HSTS. |
| `DATABASE_PATH` | No | SQLite file location (default `instance/eduguard.sqlite3`). |
| `RATELIMIT_ENABLED` | No | `1` (default) or `0` for local testing. |

---

## Data, backups and privacy

- All accounts and records are stored in one SQLite database file (`DATABASE_PATH`) on the server's persistent disk.
- **Back up:** `python scripts/backup_db.py` writes a consistent copy to `backups/`, which you can then download. Each user can also export their own data as JSON from their profile.
- Passwords and recovery codes are stored only as salted hashes (Werkzeug scrypt).
- Advisors are asked to use student references (IDs or initials), not names. Uploaded CSV files are not stored.

## Known limitations

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#free-tier-limits) for hosting limits. In short:

- **No password-reset email.** The free plan blocks most outbound connections, so the app uses **one-time recovery codes** instead.
- The free web app must be **renewed once a month** with one click, and has **100 CPU-seconds per day** (enough for a course demo).
- The model is a proof of concept trained on one Portuguese institution and is not validated for local use.

## Credits and licence

Dataset: Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). *Predict Students' Dropout and Academic Success*. UCI Machine Learning Repository, CC BY 4.0. <https://doi.org/10.24432/C5MC89>

Author: [Moontakim Moon](https://github.com/Moontakim-Moon) — written for a university course project.
