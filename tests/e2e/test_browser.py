"""End-to-end browser tests (Playwright + Chrome/Chromium).

Run:  python -m pytest tests/e2e -q
Uses CHROME_PATH if set (for example /usr/bin/google-chrome); otherwise Playwright's Chromium.
Skipped automatically when Playwright is not installed.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

import pytest

playwright_api = pytest.importorskip("playwright.sync_api")
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "Browser2026pass"


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    db = tmp_path_factory.mktemp("e2e") / "e2e.sqlite3"
    app = create_app({"DATABASE": str(db), "SECRET_KEY": "e2e", "RATELIMIT_ENABLED": False})
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    with playwright_api.sync_playwright() as p:
        kwargs = {"args": ["--no-sandbox"]}
        if os.environ.get("CHROME_PATH"):
            kwargs["executable_path"] = os.environ["CHROME_PATH"]
        try:
            b = p.chromium.launch(**kwargs)
        except Exception as exc:  # pragma: no cover
            pytest.skip(f"No browser available: {exc}")
        yield b
        b.close()


def new_page(browser, **ctx):
    context = browser.new_context(**ctx)
    page = context.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" and "fonts.g" not in m.text else None)
    page.on("pageerror", lambda e: page.console_errors.append(str(e)))
    return page


def sign_up(page, base_url, email, name="Browser Tester"):
    page.goto(f"{base_url}/signup")
    page.fill("#full_name", name)
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.fill("#confirm", PASSWORD)
    page.check("input[name=consent]")
    page.click("main button[type=submit]")
    page.wait_for_url("**/welcome")
    assert page.locator("[data-recovery-code]").inner_text().count("-") == 3
    page.click("main a.btn-primary")
    page.wait_for_url("**/dashboard")


def fill_wizard(page, ref="E2E-1"):
    page.fill("#student_ref", ref)
    for sel, val in [("#course", "12"), ("#application_mode", "1"), ("#previous_qualification", "1"),
                     ("#mother_qualification", "1"), ("#father_qualification", "1"),
                     ("#mother_occupation", "10"), ("#father_occupation", "10")]:
        page.select_option(sel, val)
    page.fill("#application_order", "1")
    page.fill("#age", "21")
    page.check("label[for=attendance-1]")
    page.check("label[for=displaced-0]")
    page.click("[data-wizard-next]")
    page.check("label[for=tuition_up_to_date-0]")
    page.check("label[for=debtor-1]")
    page.check("label[for=scholarship-0]")
    page.click("[data-wizard-next]")
    for key, val in [("units_credited", "0"), ("units_enrolled", "6"), ("units_evaluations", "9"),
                     ("units_approved", "2"), ("grade", "11.2"), ("units_without_evaluations", "1")]:
        page.fill(f"#{key}", val)


def test_full_advisor_journey(browser, base_url):
    page = new_page(browser, viewport={"width": 1366, "height": 900})
    sign_up(page, base_url, "journey@example.com")

    # Wizard: client-side validation blocks an empty step
    page.click("[data-testid=new-assessment]")
    page.click("[data-wizard-next]")
    assert page.locator(".field.has-error").count() >= 5
    fill_wizard(page)
    assert page.locator("[data-derived-ratio]").inner_text() == "33%"
    page.click("[data-wizard-submit]")
    page.wait_for_url("**/assessments/*")
    assert page.locator(".band").first.inner_text().strip() in ("High risk", "Medium risk", "Low risk")
    assert page.locator("[data-gauge] svg").count() == 1

    # What-if: passing all units lowers the simulated risk (nothing saved)
    before = page.locator("[data-whatif-p]").inner_text()
    page.locator("#wi-approved").fill("6")
    page.wait_for_selector("[data-whatif-delta].delta-down")  # (eval-based waits are blocked by our CSP)
    assert page.locator("[data-whatif-p]").inner_text() != before

    # Add a suggested action, then complete it
    page.locator("[data-add-action]").first.click()
    page.fill("#ad-note", "Book tutor")
    page.click("[data-dialog-ok]")
    page.wait_for_selector("[data-action-list] .action-item")
    page.locator("[data-action-toggle]").first.check()
    page.wait_for_selector("[data-action-list] .action-item.done")

    # Persistence after reload
    page.reload()
    assert page.locator("[data-action-list] .action-item.done").count() == 1
    assert page.locator("#status").input_value() == "support_planned"

    # Language switch to Bangla and back
    page.click(".lang-switch button[value=bn]")
    page.wait_for_load_state()
    assert page.locator("html").get_attribute("lang") == "bn"
    assert "ঝুঁকি" in page.locator("h1").inner_text() + page.locator(".band").first.inner_text()
    page.click(".lang-switch button[value=en]")
    page.wait_for_load_state()

    # Theme switch cycles and persists
    start = page.locator("html").get_attribute("data-theme")
    page.click("[data-theme-toggle]")
    changed = page.locator("html").get_attribute("data-theme")
    assert changed != start
    page.wait_for_timeout(300)
    page.reload()
    assert page.locator("html").get_attribute("data-theme") == changed

    # Cases list, search and export
    page.goto(f"{base_url}/assessments?q=E2E")
    assert page.locator("a.row-link").count() == 1

    # Sign out
    page.click("[data-menu-button]")
    page.click("[data-testid=logout]")
    page.wait_for_url(f"{base_url}/")
    page.goto(f"{base_url}/dashboard")
    assert "/login" in page.url
    assert page.console_errors == []


def test_second_user_cannot_open_first_users_case(browser, base_url):
    a = new_page(browser)
    sign_up(a, base_url, "owner@example.com")
    a.goto(f"{base_url}/assessments/new")
    fill_wizard(a, "OWNER-ONLY")
    a.click("[data-wizard-submit]")
    a.wait_for_url("**/assessments/*")
    url = a.url
    b = new_page(browser)
    sign_up(b, base_url, "intruder@example.com")
    response = b.goto(url)
    assert response.status == 404
    b.goto(f"{base_url}/assessments")
    assert "OWNER-ONLY" not in b.content()


def test_batch_upload_in_browser(browser, base_url):
    page = new_page(browser)
    sign_up(page, base_url, "batch@example.com")
    page.goto(f"{base_url}/batches/new")
    page.set_input_files("#file", str(ROOT / "app/static/sample_students.csv"))
    page.click("[data-testid=upload-batch]")
    page.wait_for_url("**/batches/*")
    assert page.locator("tbody tr").count() == 25
    assert page.console_errors == []


@pytest.mark.parametrize("width", [390, 768])
def test_responsive_layout_has_no_horizontal_overflow(browser, base_url, width):
    page = new_page(browser, viewport={"width": width, "height": 900})
    for path in ("/", "/about", "/cohort", "/login", "/signup"):
        page.goto(f"{base_url}{path}")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), path
    sign_up(page, base_url, f"mobile{width}@example.com")
    for path in ("/dashboard", "/assessments/new", "/assessments", "/batches/new", "/profile"):
        page.goto(f"{base_url}{path}")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), path
    if width < 1080:
        page.click("[data-nav-toggle]")
        assert page.locator("#main-nav").is_visible()


def test_accessibility_basics(browser, base_url):
    page = new_page(browser)
    sign_up(page, base_url, "a11y@example.com")
    for path in ("/dashboard", "/assessments/new", "/profile", "/cohort", "/about"):
        page.goto(f"{base_url}{path}")
        assert page.locator("h1").count() == 1, path
        unlabeled = page.evaluate("""() => [...document.querySelectorAll('input:not([type=hidden]), select, textarea')]
            .filter(el => !(el.labels && el.labels.length) && !el.getAttribute('aria-label') && !el.closest('[role=radiogroup]'))
            .map(el => el.name || el.id)""")
        assert unlabeled == [], (path, unlabeled)
        assert page.locator("a.skip-link").count() == 1
    for lang in ("bn", "en"):
        page.click(f".lang-switch button[value={lang}]")
        page.wait_for_load_state()
        assert page.locator("html").get_attribute("lang") == lang


def test_code_guide_and_excel_upload_in_browser(browser, base_url, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    page = new_page(browser, viewport={"width": 390, "height": 900}, accept_downloads=True)
    sign_up(page, base_url, "excel@example.com")
    page.goto(f"{base_url}/batches/new")
    with page.expect_download() as info:
        page.click("[data-testid=template-xlsx]")
    template = tmp_path / "template.xlsx"
    info.value.save_as(template)
    wb = openpyxl.load_workbook(template)
    ws = wb["Students"]
    ws["A3"] = "XL-BROWSER"
    for col in range(2, ws.max_column + 1):
        ws.cell(row=3, column=col, value=ws.cell(row=2, column=col).value)
    ws["B3"] = "Informatics Engineering"
    wb.save(template)
    page.set_input_files("#file", str(template))
    page.click("[data-testid=upload-batch]")
    page.wait_for_url("**/batches/*")
    assert page.locator("tbody tr").count() == 2
    page.goto(f"{base_url}/batches/code-guide")
    assert page.locator("h1").count() == 1
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    page.click(".lang-switch button[value=bn]")
    page.wait_for_load_state()
    assert "কোড নির্দেশিকা" in page.locator("h1").inner_text()
    assert page.console_errors == []
