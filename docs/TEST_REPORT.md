# Test report

Run on 2026-11-30 in the build environment (Linux, Python 3.13, Flask 3.1.3, NumPy 2.5, Google Chrome for browser tests).

| Suite | Command | Result |
|---|---|---|
| Unit + integration | `python -m pytest tests/unit tests/integration` | **52 passed, 0 failed** |
| End-to-end (Chrome) | `CHROME_PATH=/usr/bin/google-chrome python -m pytest tests/e2e` | **6 passed, 0 failed** |
| Type check | `python -m mypy app --ignore-missing-imports` | no issues in 23 modules |
| TypeScript | `tsc -p tsconfig.json` (strict) | no errors |
| Model fidelity | `python scripts/export_model.py` | max probability difference vs. scikit-learn pipeline: 4.4e-16 (train), 3.3e-16 (validation) |
| Production config | `EDUGUARD_ENV=production` | Secure cookies, HSTS header, refuses to start without `SECRET_KEY` |

## Manual checks (screenshots taken in Chrome)

- Landing, sign-up, recovery code, dashboard, 3-step wizard, result page, what-if, support plan, cohort map.
- English and বাংলা; light and dark; 1366 px desktop and 390 px phone. No console errors; no horizontal overflow.

## Not verified here

- **The live deployment.** It needs the project owner's PythonAnywhere account (see `docs/DEPLOYMENT.md`, "Smoke test after deployment").
- **Google Fonts.** They were blocked in the build environment, so system fallback fonts were used. They load normally for real users.
- **Screen readers.** Basic checks were automated (labels, headings, skip link, language attribute); no manual screen-reader session was done.

## Test list

### Unit and integration
- tests/unit/test_engine.py::test_engineered_features_match_notebook PASSED
- tests/unit/test_engine.py::test_probabilities_match_sklearn_pipeline PASSED
- tests/unit/test_engine.py::test_unknown_category_goes_to_infrequent_column PASSED
- tests/unit/test_engine.py::test_bands_follow_thresholds PASSED
- tests/unit/test_engine.py::test_explanation_sums_to_logit_difference PASSED
- tests/unit/test_engine.py::test_suggestions_never_use_sensitive_attributes PASSED
- tests/unit/test_engine.py::test_no_units_suggests_record_check PASSED
- tests/unit/test_inputs_i18n_csv.py::test_valid_inputs_are_converted_to_features PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change0-units_approved-more_than_enrolled] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change1-units_credited-more_than_enrolled] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change2-units_without_evaluations-more_than_enrolled] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change3-grade-grade_without_approved] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change4-grade-grade_below_pass] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change5-age-out_of_range] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change6-age-whole_number] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change7-course-invalid_option] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change8-debtor-invalid_option] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change9-course-required] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_invalid_inputs_are_rejected[change10-age-required] PASSED
- tests/unit/test_inputs_i18n_csv.py::test_bangla_digits_are_accepted PASSED
- tests/unit/test_inputs_i18n_csv.py::test_translation_catalogs_have_identical_keys_and_placeholders PASSED
- tests/unit/test_inputs_i18n_csv.py::test_every_static_template_key_exists PASSED
- tests/unit/test_inputs_i18n_csv.py::test_every_category_label_has_both_languages PASSED
- tests/unit/test_inputs_i18n_csv.py::test_csv_template_round_trip PASSED
- tests/unit/test_inputs_i18n_csv.py::test_csv_reports_row_errors_and_missing_columns PASSED
- tests/unit/test_inputs_i18n_csv.py::test_csv_row_limit PASSED
- tests/unit/test_inputs_i18n_csv.py::test_csv_export_neutralises_formulas PASSED
- tests/integration/test_auth_and_security.py::test_signup_shows_recovery_code_once_and_logs_in PASSED
- tests/integration/test_auth_and_security.py::test_signup_validation PASSED
- tests/integration/test_auth_and_security.py::test_password_is_hashed PASSED
- tests/integration/test_auth_and_security.py::test_login_logout_and_protected_pages PASSED
- tests/integration/test_auth_and_security.py::test_open_redirect_is_blocked PASSED
- tests/integration/test_auth_and_security.py::test_csrf_is_required PASSED
- tests/integration/test_auth_and_security.py::test_recovery_code_resets_password_and_rotates PASSED
- tests/integration/test_auth_and_security.py::test_password_change_signs_out_other_sessions PASSED
- tests/integration/test_auth_and_security.py::test_login_rate_limit PASSED
- tests/integration/test_auth_and_security.py::test_security_headers PASSED
- tests/integration/test_auth_and_security.py::test_health PASSED
- tests/integration/test_workflows_and_isolation.py::test_assessment_is_saved_with_prediction PASSED
- tests/integration/test_workflows_and_isolation.py::test_invalid_assessment_is_not_saved PASSED
- tests/integration/test_workflows_and_isolation.py::test_edit_case_actions_and_delete PASSED
- tests/integration/test_workflows_and_isolation.py::test_two_users_cannot_see_or_change_each_others_data PASSED
- tests/integration/test_workflows_and_isolation.py::test_batch_upload_isolation_and_delete PASSED
- tests/integration/test_workflows_and_isolation.py::test_batch_rejects_bad_files PASSED
- tests/integration/test_workflows_and_isolation.py::test_search_filter_sort_and_pagination PASSED
- tests/integration/test_workflows_and_isolation.py::test_what_if_prediction_does_not_save PASSED
- tests/integration/test_workflows_and_isolation.py::test_language_and_theme_preferences_persist PASSED
- tests/integration/test_workflows_and_isolation.py::test_visitor_language_cookie PASSED
- tests/integration/test_workflows_and_isolation.py::test_account_export_and_deletion PASSED
- tests/integration/test_workflows_and_isolation.py::test_admin_area_is_protected_and_privacy_preserving PASSED
- tests/integration/test_workflows_and_isolation.py::test_last_admin_cannot_delete_account PASSED
- tests/integration/test_workflows_and_isolation.py::test_migrations_are_idempotent PASSED

### End-to-end
- tests/e2e/test_browser.py::test_full_advisor_journey PASSED
- tests/e2e/test_browser.py::test_second_user_cannot_open_first_users_case PASSED
- tests/e2e/test_browser.py::test_batch_upload_in_browser PASSED
- tests/e2e/test_browser.py::test_responsive_layout_has_no_horizontal_overflow[390] PASSED
- tests/e2e/test_browser.py::test_responsive_layout_has_no_horizontal_overflow[768] PASSED
- tests/e2e/test_browser.py::test_accessibility_basics PASSED
