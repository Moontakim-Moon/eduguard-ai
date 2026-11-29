# Data model

Schema: `app/migrations/001_initial.sql` (applied automatically at start-up and by `flask --app wsgi init-db`; applied versions are recorded in `schema_migrations`).

```
users 1───* assessments *───0..1 batches
  │              │
  │              └──* case_actions
  └──* batches
audit_log (user_id nullable, SET NULL on user deletion)
rate_limits (bucket → hits in current window)
```

| Table | Purpose | Key columns and rules |
|---|---|---|
| `users` | Accounts | `email` unique (case-insensitive), `password_hash` and `recovery_code_hash` (scrypt), `role` ∈ {advisor, admin}, `language` ∈ {en, bn}, `theme` ∈ {system, light, dark}, `is_active`, `session_version` (incremented on password change or disable, which signs out every session) |
| `assessments` | One saved prediction for one student reference | `public_id` (random, used in URLs), `owner_id` → users (CASCADE), `batch_id` → batches (SET NULL), `inputs_json` (20 raw inputs as codes/numbers), `p_dropout`/`p_enrolled`/`p_graduate` (CHECK 0–1), `risk_band`, `factors_json` (top SHAP factors), `model_version`, `status` ∈ {new, in_review, support_planned, closed}, `notes` |
| `case_actions` | Support-plan items | `assessment_id` (CASCADE), `owner_id`, `action_key` (suggestion key or `custom`), `note`, `status` ∈ {planned, done}, `due_date`, `completed_at` |
| `batches` | One CSV upload | `public_id`, `owner_id`, `filename`, `row_count`, `error_count` (the file itself is not stored) |
| `audit_log` | Who did what and when | `action` (for example `assessment.created`), `entity`, `entity_id`, short `detail`. Never stores passwords, codes or student inputs. |
| `rate_limits` | Login/sign-up/recovery throttling | fixed-window counters |

Indexes support the common queries: `(owner_id, created_at)`, `(owner_id, risk_band)`, `(owner_id, status)`, `(owner_id, student_ref)`, `batch_id`, `(owner_id, status)` on actions, audit by date and user.

## Ownership and access rules

- Every service function takes the signed-in user's id and includes `owner_id = ?` in its SQL, so another user's record behaves exactly like a missing record (HTTP 404).
- Administrators can list accounts, change roles, disable accounts and read the audit log. They have no route that returns another user's assessments.
- Deleting an account deletes its batches, assessments and actions (foreign-key cascades in one transaction) and leaves an anonymous `account.deleted` audit entry.

## Transactions

- Creating a batch inserts the batch row and all valid assessments in one transaction (all or nothing).
- Account deletion and batch deletion (with assessments) are single transactions.

## Backup and export

- `python scripts/backup_db.py` uses SQLite's online backup API to write a consistent copy to `backups/` while the app is running.
- Users can download their own data (`/profile/export.json`) and cases (`/assessments/export.csv`). Exported CSV cells starting with `= + - @` are prefixed to prevent spreadsheet formula injection.

## Free-plan storage

PythonAnywhere's free plan gives 512 MB of disk. One assessment is about 2 KB, so the database can hold well over 100,000 assessments.
