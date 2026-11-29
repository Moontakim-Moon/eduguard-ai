import re

from tests.conftest import csrf_from


def signup(client, email="new@example.com", password="Password123x", **extra):
    token = csrf_from(client.get("/signup"))
    data = {"csrf_token": token, "full_name": "New Person", "email": email, "password": password,
            "confirm": password, "consent": "1"}
    data.update(extra)
    return client.post("/signup", data=data)


def test_signup_shows_recovery_code_once_and_logs_in(client):
    r = signup(client)
    assert r.status_code == 302 and r.headers["Location"].endswith("/welcome")
    page = client.get("/welcome").get_data(as_text=True)
    assert re.search(r"[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}", page)
    assert client.get("/welcome").status_code == 302  # only shown once
    assert client.get("/dashboard").status_code == 200


def test_signup_validation(client):
    assert signup(client, password="short").status_code == 400
    assert signup(client, password="onlyletterspassword").status_code == 400
    assert signup(client, email="not-an-email").status_code == 400
    assert signup(client, consent="").status_code == 400
    signup(client, email="dup@example.com")
    client.post("/logout", data={"csrf_token": csrf_from(client.get("/dashboard"))})
    assert signup(client, email="DUP@example.com").status_code == 400  # case-insensitive


def test_password_is_hashed(app, make_user):
    make_user("hash@example.com", password="Password123x")
    from app.db import connect
    conn = connect(app.config["DATABASE"])
    row = conn.execute("SELECT password_hash, recovery_code_hash FROM users").fetchone()
    assert "Password123x" not in row["password_hash"] and row["password_hash"].startswith(("scrypt:", "pbkdf2:"))
    assert row["recovery_code_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_login_logout_and_protected_pages(app, make_user):
    user = make_user("login@example.com")
    user.post("/logout")
    for path in ("/dashboard", "/assessments", "/assessments/new", "/batches", "/profile"):
        r = user.client.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path
    assert user.client.post("/api/predict", json={}).status_code in (400, 401)
    token = csrf_from(user.client.get("/login"))
    bad = user.client.post("/login", data={"csrf_token": token, "email": "login@example.com", "password": "wrong"})
    assert bad.status_code == 400
    good = user.client.post("/login", data={"csrf_token": token, "email": "LOGIN@example.com", "password": "Password123x"})
    assert good.status_code == 302 and user.client.get("/dashboard").status_code == 200


def test_open_redirect_is_blocked(make_user):
    user = make_user("redirect@example.com")
    user.post("/logout")
    token = csrf_from(user.client.get("/login"))
    r = user.client.post("/login?next=//evil.example/x", data={"csrf_token": token, "email": "redirect@example.com",
                                                             "password": "Password123x"})
    assert r.headers["Location"].endswith("/dashboard")


def test_csrf_is_required(make_user):
    user = make_user("csrf@example.com")
    assert user.client.post("/assessments/new", data={"student_ref": "x"}).status_code == 400
    assert user.client.post("/api/predict", json={"inputs": {}}).status_code == 400


def test_recovery_code_resets_password_and_rotates(make_user):
    user = make_user("recover@example.com")
    old_code = user.recovery_code
    user.post("/logout")
    token = csrf_from(user.client.get("/recover"))
    wrong = user.client.post("/recover", data={"csrf_token": token, "email": "recover@example.com", "code": "0000-0000-0000-0000",
                                               "password": "NewPassword123", "confirm": "NewPassword123"})
    assert wrong.status_code == 400
    r = user.client.post("/recover", data={"csrf_token": token, "email": "recover@example.com", "code": old_code.lower(),
                                           "password": "NewPassword123", "confirm": "NewPassword123"})
    assert r.status_code == 302
    assert "data-recovery-code" in user.client.get("/welcome").get_data(as_text=True)
    user.refresh_token()
    user.post("/logout")
    token = csrf_from(user.client.get("/recover"))
    reuse = user.client.post("/recover", data={"csrf_token": token, "email": "recover@example.com", "code": old_code,
                                               "password": "Another123456", "confirm": "Another123456"})
    assert reuse.status_code == 400  # old code no longer works


def test_password_change_signs_out_other_sessions(app, make_user):
    user = make_user("sessions@example.com")
    other = app.test_client()
    token = csrf_from(other.get("/login"))
    other.post("/login", data={"csrf_token": token, "email": "sessions@example.com", "password": "Password123x"})
    assert other.get("/dashboard").status_code == 200
    user.post("/profile/password", {"current_password": "Password123x", "password": "Changed12345", "confirm": "Changed12345"})
    assert other.get("/dashboard").status_code == 302
    assert user.client.get("/dashboard").status_code == 200


def test_login_rate_limit(app):
    app.config["RATELIMIT_ENABLED"] = True
    client = app.test_client()
    token = csrf_from(client.get("/login"))
    codes = [client.post("/login", data={"csrf_token": token, "email": "x@example.com", "password": "nope"}).status_code
             for _ in range(10)]
    assert codes[-1] == 429


def test_security_headers(client):
    r = client.get("/")
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    cookie = r.headers.get("Set-Cookie", "")
    if cookie:
        assert "HttpOnly" in cookie


def test_health(client):
    data = client.get("/health").get_json()
    assert data["status"] == "ok" and data["database"] is True
