# Requirements checklist

Sources: **P** = project proposal ("Final EduGuard_AI_Project_Proposal.docx", sections 7, 9, 13, Table 3), **N** = project notebooks (training, tuning and explainability), **S** = application specification (accounts, database, bilingual, themes, deployment).

| # | Requirement | Src | Implementation | Test |
|---|---|---|---|---|
| 1 | Student input form for the selected stage's features, readable labels, input validation | P §13 | 3-step wizard; `services/inputs.py`; `ml/labels.py` (official UCI labels, EN/BN) | `test_invalid_inputs_are_rejected`, `test_full_advisor_journey` |
| 2 | Predicted outcome, class probabilities, Dropout risk score, Low/Medium/High band | P §7, §13 | `ml/engine.py`; result page | `test_probabilities_match_sklearn_pipeline`, `test_bands_follow_thresholds` |
| 3 | Bands from validation precision/recall, not arbitrary | P §9.5, N | thresholds from `risk_thresholds.json` (0.3707 / 0.1113) | `test_bands_follow_thresholds` |
| 4 | Per-student SHAP explanation of factors raising/lowering Dropout risk | P §9.6, §13 | exact linear SHAP in `engine.explain`, grouped per feature | `test_explanation_sums_to_logit_difference` |
| 5 | Rule-based support suggestions (Table 3); never use sensitive attributes | P Table 3 | `ml/suggestions.py`, data-driven thresholds from training set | `test_suggestions_never_use_sensitive_attributes`, `test_no_units_suggests_record_check` |
| 6 | Risk summary page: CSV upload, students per band, ranked highest-risk list | P §13 | batch upload, batch detail, ranked CSV export | `test_batch_upload_isolation_and_delete`, `test_batch_upload_in_browser` |
| 7 | Output is advisory, trained on Portuguese data, not locally validated | P §13 | footer, result disclaimer, model card | manual + e2e page checks |
| 8 | Final model: LR Stage B, 23 features, no sensitive attributes, uncalibrated | N | `model_params.json` exported and verified | `test_probabilities_match_sklearn_pipeline` |
| 9 | Associations, not causes | P §9.6 | wording on result, what-if and model card | — |
| 10 | Sign-up, sign-in, sign-out, sessions, protected pages, password recovery | S | `routes/auth.py`, `security.py`, recovery codes | `test_login_logout_and_protected_pages`, `test_recovery_code_resets_password_and_rotates` |
| 11 | Hashed passwords | S | Werkzeug scrypt | `test_password_is_hashed` |
| 12 | Per-user data isolation (no IDOR) | S | `owner_id` in every query, random public IDs | `test_two_users_cannot_see_or_change_each_others_data`, `test_second_user_cannot_open_first_users_case` |
| 13 | Roles and server-side permissions; admin area | S | `@admin_required`, admin pages, CLI `set-role` | `test_admin_area_is_protected_and_privacy_preserving` |
| 14 | Persistent structured database, migrations, constraints, indexes, timestamps | S | SQLite + `migrations/001_initial.sql` | `test_migrations_are_idempotent`, persistence in e2e (reload) |
| 15 | Transactions for multi-step operations | S | batch creation, deletions | `test_batch_upload_isolation_and_delete` |
| 16 | Dashboard, history, search, filter, sort, pagination, export | S | dashboard, cases list, timeline, CSV/JSON export | `test_search_filter_sort_and_pagination`, `test_account_export_and_deletion` |
| 17 | Audit trail without sensitive data | S | `services/audit.py`, admin audit page | `test_admin_area_is_protected_and_privacy_preserving` |
| 18 | Complete English and Bangla interface | S | `translations/en.json` and `bn.json` (661 keys each), Bangla digits | `test_translation_catalogs_have_identical_keys_and_placeholders`, `test_every_static_template_key_exists`, `test_language_and_theme_preferences_persist` |
| 19 | Light, dark and system themes, remembered | S | CSS variables, toggle, profile and cookie | `test_full_advisor_journey` (theme persists after reload) |
| 20 | Responsive layout, no horizontal overflow | S | responsive CSS, mobile tables and menu | `test_responsive_layout_has_no_horizontal_overflow` (390 px, 768 px) |
| 21 | Purposeful animation and 3D, reduced-motion support | S | reveal and gauge animations; 3D cohort map with lazy start | manual screenshots; reduced-motion CSS |
| 22 | Accessibility basics | S | labels, skip link, focus, aria-live, keyboard 3D | `test_accessibility_basics` |
| 23 | Security: CSRF, XSS (autoescape and CSP), headers, rate limits, safe uploads, open-redirect guard | S | `security.py`, CSV limits, `safe_next` | `test_csrf_is_required`, `test_security_headers`, `test_login_rate_limit`, `test_open_redirect_is_blocked`, `test_batch_rejects_bad_files` |
| 24 | Account data export and safe deletion | S | profile export, deletion with password and typed word, last-admin guard | `test_account_export_and_deletion`, `test_last_admin_cannot_delete_account` |
| 25 | Zero-cost deployment with public URL | S | PythonAnywhere guide | **Needs the owner's PythonAnywhere account** (see DEPLOYMENT.md) |
| 26 | Health check, error handling | S | `/health`, error pages, logged 500s | `test_health` |
| 27 | Batch files usable without knowing codes: readable option names (EN/BN), Excel template with dropdowns, code guide, helpful errors | S | `services/category_lookup.py`, `services/xlsx_template.py`, `csv_io.parse_xlsx`, `/batches/template.xlsx`, `/batches/code-guide` | `tests/unit/test_batch_files.py`, `tests/integration/test_batch_files.py`, `test_code_guide_and_excel_upload_in_browser` |
