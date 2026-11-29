import io
import json
from pathlib import Path

from app.db import connect
from tests.conftest import VALID_FORM, csrf_from

ROOT = Path(__file__).resolve().parents[2]


def test_assessment_is_saved_with_prediction(app, make_user):
    user = make_user()
    pid = user.create_assessment("S-1042", notes="first contact")
    page = user.client.get(f"/assessments/{pid}").get_data(as_text=True)
    assert "S-1042" in page and "data-gauge" in page
    row = connect(app.config["DATABASE"]).execute("SELECT * FROM assessments WHERE public_id = ?", (pid,)).fetchone()
    assert row["risk_band"] in ("low", "medium", "high")
    assert abs(row["p_dropout"] + row["p_enrolled"] + row["p_graduate"] - 1) < 1e-9
    assert json.loads(row["inputs_json"])["Course"] == 12


def test_invalid_assessment_is_not_saved(app, make_user):
    user = make_user()
    r = user.post("/assessments/new", dict(VALID_FORM, student_ref="S-1", units_approved="9"))
    assert r.status_code == 400
    assert connect(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 0


def test_edit_case_actions_and_delete(app, make_user):
    user = make_user()
    pid = user.create_assessment("S-7")
    assert user.post(f"/assessments/{pid}/edit", dict(VALID_FORM,
                                                      student_ref="S-7b", units_approved="6", grade="15")).status_code == 302
    r = user.post(f"/assessments/{pid}/case", {"status": "in_review", "notes": "called"})
    assert r.status_code == 302
    action = user.api(f"/api/assessments/{pid}/actions", {"action_key": "academic_support", "note": "tutor", "due_date": "2026-12-05"})
    assert action.status_code == 201
    aid = action.get_json()["action"]["id"]
    assert user.api(f"/api/actions/{aid}/status", {"done": True}).get_json()["action"]["status"] == "done"
    assert user.api(f"/api/assessments/{pid}/actions", {"action_key": "hack"}).status_code == 404
    assert user.api(f"/api/assessments/{pid}/actions", {"action_key": "custom", "due_date": "tomorrow"}).status_code == 400
    page = user.client.get(f"/assessments/{pid}").get_data(as_text=True)
    assert "S-7b" in page and "called" in page
    assert user.post(f"/assessments/{pid}/delete").status_code == 302
    db = connect(app.config["DATABASE"])
    assert db.execute("SELECT COUNT(*) FROM case_actions").fetchone()[0] == 0  # cascade


def test_two_users_cannot_see_or_change_each_others_data(app, make_user):
    alice = make_user("alice@example.com")
    bob = make_user("bob@example.com")
    pid = alice.create_assessment("ALICE-1")
    aid = alice.api(f"/api/assessments/{pid}/actions", {"action_key": "custom", "note": "secret"}).get_json()["action"]["id"]

    assert bob.client.get(f"/assessments/{pid}").status_code == 404
    assert bob.client.get(f"/assessments/{pid}/edit").status_code == 404
    assert bob.post(f"/assessments/{pid}/case", {"status": "closed", "notes": "x"}).status_code == 404
    assert bob.post(f"/assessments/{pid}/delete").status_code == 404
    assert bob.api(f"/api/assessments/{pid}/actions", {"action_key": "custom"}).status_code == 404
    assert bob.api(f"/api/actions/{aid}/status", {"done": True}).status_code == 404
    assert bob.api(f"/api/actions/{aid}/delete").status_code == 404
    assert "ALICE-1" not in bob.client.get("/assessments").get_data(as_text=True)
    assert "ALICE-1" not in bob.client.get("/assessments/export.csv").get_data(as_text=True)
    assert "ALICE-1" not in bob.client.get("/dashboard").get_data(as_text=True)
    assert json.loads(bob.client.get("/profile/export.json").data)["assessments"] == []
    # Alice's data is unchanged
    row = connect(app.config["DATABASE"]).execute("SELECT status FROM assessments WHERE public_id = ?", (pid,)).fetchone()
    assert row["status"] == "support_planned"


def test_batch_upload_isolation_and_delete(app, make_user):
    alice = make_user("alice2@example.com")
    bob = make_user("bob2@example.com")
    sample = (ROOT / "app/static/sample_students.csv").read_bytes()
    r = alice.post("/batches/new", {"file": (io.BytesIO(sample), "group.csv")}, content_type="multipart/form-data")
    assert r.status_code == 302
    bid = r.headers["Location"].rsplit("/", 1)[1]
    assert "VAL-001" in alice.client.get(f"/batches/{bid}").get_data(as_text=True)
    assert alice.client.get(f"/batches/{bid}/export.csv").status_code == 200
    assert bob.client.get(f"/batches/{bid}").status_code == 404
    assert bob.client.get(f"/batches/{bid}/export.csv").status_code == 404
    assert bob.post(f"/batches/{bid}/delete", {"with_assessments": "1"}).status_code == 404
    assert alice.post(f"/batches/{bid}/delete", {"with_assessments": "1"}).status_code == 302
    assert connect(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 0


def test_batch_rejects_bad_files(make_user):
    user = make_user()
    assert user.post("/batches/new", {"file": (io.BytesIO(b"a,b\n1,2\n"), "x.csv")},
                     content_type="multipart/form-data").status_code == 400
    assert user.post("/batches/new", {"file": (io.BytesIO(b"hello"), "x.exe")},
                     content_type="multipart/form-data").status_code == 400
    big = io.BytesIO(b"x" * (2 * 1024 * 1024))
    assert user.post("/batches/new", {"file": (big, "big.csv")}, content_type="multipart/form-data").status_code == 413


def test_search_filter_sort_and_pagination(app, make_user):
    user = make_user()
    for i in range(23):
        user.create_assessment(f"R-{i:02d}", units_approved=6 if i % 2 else 0, grade=14 if i % 2 else 0)
    page1 = user.client.get("/assessments").get_data(as_text=True)
    assert page1.count('class="row-link"') == 20
    page2 = user.client.get("/assessments?page=2").get_data(as_text=True)
    assert page2.count('class="row-link"') == 3
    one = user.client.get("/assessments?q=R-07").get_data(as_text=True)
    assert one.count('class="row-link"') == 1
    high = user.client.get("/assessments?band=high&sort=risk_desc").get_data(as_text=True)
    assert "R-00" in high and "R-01" not in high
    assert user.client.get("/assessments?q=%25_'\"").status_code == 200  # wildcard / quote safe


def test_what_if_prediction_does_not_save(app, make_user):
    user = make_user()
    inputs = {k: v for k, v in VALID_FORM.items()}
    r = user.api("/api/predict", {"inputs": inputs})
    assert r.status_code == 200 and 0 <= r.get_json()["p_dropout"] <= 1
    assert user.api("/api/predict", {"inputs": dict(inputs, units_approved="20")}).status_code == 400
    assert connect(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 0


def test_language_and_theme_preferences_persist(make_user):
    user = make_user()
    user.post("/preferences", {"lang": "bn", "theme": "dark"})
    page = user.client.get("/dashboard").get_data(as_text=True)
    assert 'lang="bn"' in page and 'data-theme="dark"' in page and "ড্যাশবোর্ড" in page
    user.post("/logout")
    user.client.delete_cookie("lang")
    token = csrf_from(user.client.get("/login"))
    user.client.post("/login", data={"csrf_token": token, "email": user.email, "password": user.password})
    assert 'lang="bn"' in user.client.get("/dashboard").get_data(as_text=True)


def test_visitor_language_cookie(client):
    token = csrf_from(client.get("/"))
    client.post("/preferences", data={"csrf_token": token, "lang": "bn"})
    assert "অ্যাকাউন্ট খুলুন" in client.get("/").get_data(as_text=True)


def test_account_export_and_deletion(app, make_user):
    user = make_user("leaving@example.com")
    user.create_assessment("GONE-1")
    data = json.loads(user.client.get("/profile/export.json").data)
    assert data["profile"]["email"] == "leaving@example.com" and data["assessments"][0]["student_ref"] == "GONE-1"
    assert "password_hash" not in json.dumps(data)
    r = user.post("/profile/delete", {"current_password": "wrong", "confirm_text": "DELETE"})
    assert user.client.get("/dashboard").status_code == 200
    r = user.post("/profile/delete", {"current_password": user.password, "confirm_text": "DELETE"})
    assert r.status_code == 302
    db = connect(app.config["DATABASE"])
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0] == 0


def test_admin_area_is_protected_and_privacy_preserving(app, make_user):
    advisor = make_user("adv@example.com")
    advisor.create_assessment("PRIVATE-REF")
    admin = make_user("boss@example.com")
    assert admin.client.get("/admin/").status_code == 403
    runner = app.test_cli_runner()
    result = runner.invoke(args=["set-role", "boss@example.com", "admin"])
    assert "Updated 1" in result.output
    page = admin.client.get("/admin/").get_data(as_text=True)
    assert "adv@example.com" in page and "PRIVATE-REF" not in page
    assert advisor.client.get("/admin/").status_code == 403
    assert advisor.client.get("/admin/audit").status_code == 403
    adv_id = connect(app.config["DATABASE"]).execute("SELECT id FROM users WHERE email = 'adv@example.com'").fetchone()[0]
    assert advisor.post(f"/admin/users/{adv_id}/role", {"role": "admin"}).status_code == 403
    # Admin disables the advisor -> advisor is signed out immediately
    assert admin.post(f"/admin/users/{adv_id}/active").status_code == 302
    assert advisor.client.get("/dashboard").status_code == 302
    audit = admin.client.get("/admin/audit").get_data(as_text=True)
    assert "admin.user_deactivated" in audit and "PRIVATE-REF" not in audit
    # Admin cannot open the advisor's assessment
    pid = connect(app.config["DATABASE"]).execute("SELECT public_id FROM assessments").fetchone()[0]
    assert admin.client.get(f"/assessments/{pid}").status_code == 404


def test_last_admin_cannot_delete_account(app, make_user):
    admin = make_user("only@example.com")
    app.test_cli_runner().invoke(args=["set-role", "only@example.com", "admin"])
    admin.post("/profile/delete", {"current_password": admin.password, "confirm_text": "DELETE"})
    assert connect(app.config["DATABASE"]).execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_migrations_are_idempotent(app):
    from app.db import migrate
    assert migrate(app.config["DATABASE"]) == []
