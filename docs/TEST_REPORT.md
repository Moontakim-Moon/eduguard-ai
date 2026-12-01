# Test report

Last run on 2026-12-02 in the build environment (Linux, Python 3.13, Flask 3.1, NumPy 2.5, openpyxl 3.1.5, Google Chrome for browser tests).

| Suite | Command | Result |
|---|---|---|
| Unit + integration | `python -m pytest tests/unit tests/integration` | **105 passed, 0 failed** |
| End-to-end (Chrome) | `CHROME_PATH=/usr/bin/google-chrome python -m pytest tests/e2e` | **7 passed, 0 failed** |
| Type check | `python -m mypy app --ignore-missing-imports` | no issues in 25 modules |
| TypeScript | `tsc -p tsconfig.json` (strict) | no errors |
| Model fidelity | `python scripts/export_model.py` | max probability difference vs. scikit-learn pipeline: 4.4e-16 (train), 3.3e-16 (validation) |
| Production config | `EDUGUARD_ENV=production` | Secure cookies, HSTS header, refuses to start without `SECRET_KEY` |
| Excel template compatibility | Opened and re-saved with LibreOffice (headless) | 20 data validations kept; the re-saved file uploads without errors |

## Manual checks (screenshots taken in Chrome)

- Landing, sign-up, recovery code, dashboard, 3-step wizard, result page, what-if, support plan, cohort map.
- Batch upload page with row errors and suggestions; code guide page (English and বাংলা).
- English and বাংলা; light and dark; 1366 px desktop and 390 px phone. No console errors; no horizontal overflow.

## Not verified here

- **The live deployment** after this update. Run the commands in `docs/DEPLOYMENT.md` → "Updating the live site", then the smoke test.
- **Microsoft Excel itself.** The template was checked with openpyxl and LibreOffice, and the dropdown formulas use Excel's own format.
- **Google Fonts.** They were blocked in the build environment, so system fallback fonts were used. They load normally for real users.
- **Screen readers.** Basic checks were automated (labels, headings, skip link, language attribute); no manual screen-reader session was done.

## Test list

### Unit and integration
- tests/unit/test_batch_files.py::test_normalize_handles_case_spaces_dashes_and_bangla_digits PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[12] PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[12.0] PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[\u09e7\u09e8] PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[Nursing] PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[nursing] PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[  NURSING  ] PASSED
- tests/unit/test_batch_files.py::test_course_accepts_code_english_and_bangla[\u09a8\u09be\u09b0\u09cd\u09b8\u09bf\u0982] PASSED
- tests/unit/test_batch_files.py::test_dash_and_case_variants[1st phase \u2013 general contingent] PASSED
- tests/unit/test_batch_files.py::test_dash_and_case_variants[1st phase - general contingent] PASSED
- tests/unit/test_batch_files.py::test_dash_and_case_variants[1ST PHASE\u2014GENERAL CONTINGENT] PASSED
- tests/unit/test_batch_files.py::test_dash_and_case_variants[\u09e7\u09ae \u09a7\u09be\u09aa \u2013 \u09b8\u09be\u09a7\u09be\u09b0\u09a3 \u0995\u09cb\u099f\u09be] PASSED
- tests/unit/test_batch_files.py::test_dash_and_case_variants[\u09e7\u09ae \u09a7\u09be\u09aa - \u09b8\u09be\u09a7\u09be\u09b0\u09a3 \u0995\u09cb\u099f\u09be] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[Yes-1] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[y-1] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[TRUE-1] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[1-1] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[\u09b9\u09cd\u09af\u09be\u0981-1] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[No-0] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[n-0] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[false-0] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[0-0] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[\u09a8\u09be-0] PASSED
- tests/unit/test_batch_files.py::test_yes_no_columns[\u09e6-0] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[Daytime-1] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[day-1] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[\u09a6\u09bf\u09a8\u09c7\u09b0 \u09ac\u09c7\u09b2\u09be-1] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[1-1] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[Evening-0] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[\u09b8\u09a8\u09cd\u09a7\u09cd\u09af\u09be-0] PASSED
- tests/unit/test_batch_files.py::test_attendance_words[0-0] PASSED
- tests/unit/test_batch_files.py::test_unknown_values_and_passthrough PASSED
- tests/unit/test_batch_files.py::test_every_option_name_maps_back_to_its_code PASSED
- tests/unit/test_batch_files.py::test_option_names_are_unique_within_each_column PASSED
- tests/unit/test_batch_files.py::test_suggestions PASSED
- tests/unit/test_batch_files.py::test_csv_with_readable_names_in_both_languages PASSED
- tests/unit/test_batch_files.py::test_template_contains_example_row_that_parses PASSED
- tests/unit/test_batch_files.py::test_codes_still_work PASSED
- tests/unit/test_batch_files.py::test_error_rows_include_value_and_suggestions PASSED
- tests/unit/test_batch_files.py::test_header_matching_ignores_case_and_accepts_short_keys PASSED
- tests/unit/test_batch_files.py::test_xlsx_template_structure PASSED
- tests/unit/test_batch_files.py::test_xlsx_round_trip_with_labels PASSED
- tests/unit/test_batch_files.py::test_xlsx_numbers_from_excel_cells PASSED
- tests/unit/test_batch_files.py::test_corrupt_or_fake_xlsx_is_rejected PASSED
- tests/unit/test_batch_files.py::test_xlsx_row_limit_and_missing_columns PASSED
- tests/unit/test_batch_files.py::test_xlsx_formulas_are_not_executed PASSED
- tests/unit/test_batch_files.py::test_code_guide_rows_cover_every_option PASSED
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
- tests/integration/test_batch_files.py::test_new_pages_require_login PASSED
- tests/integration/test_batch_files.py::test_templates_and_code_guide_when_logged_in PASSED
- tests/integration/test_batch_files.py::test_bangla_template_uses_bangla_names PASSED
- tests/integration/test_batch_files.py::test_xlsx_upload_with_labels_creates_batch PASSED
- tests/integration/test_batch_files.py::test_csv_upload_with_names_and_helpful_errors PASSED
- tests/integration/test_batch_files.py::test_wrong_file_types_are_rejected PASSED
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
- tests/e2e/test_browser.py::test_code_guide_and_excel_upload_in_browser PASSED
