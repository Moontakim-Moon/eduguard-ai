import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402

VALID_FORM = {
    "course": "12", "application_mode": "1", "application_order": "1", "attendance": "1",
    "previous_qualification": "1", "age": "19", "displaced": "1", "mother_qualification": "1",
    "father_qualification": "1", "mother_occupation": "10", "father_occupation": "10",
    "tuition_up_to_date": "0", "debtor": "1", "scholarship": "0", "units_credited": "0",
    "units_enrolled": "6", "units_evaluations": "8", "units_approved": "2", "grade": "11",
    "units_without_evaluations": "1",
}


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "SECRET_KEY": "test-secret",
        "TESTING": True,
        "RATELIMIT_ENABLED": False,
    })


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf_from(response) -> str:
    match = re.search(r'name="csrf-token" content="([^"]+)"', response.get_data(as_text=True))
    assert match, "CSRF meta tag missing"
    return match.group(1)


class Session:
    """A browser-like test session for one user."""

    def __init__(self, app, email: str, password: str = "Password123x", name: str = "Test Advisor"):
        self.client = app.test_client()
        self.email = email
        self.password = password
        self.token = csrf_from(self.client.get("/signup"))
        r = self.client.post("/signup", data={"csrf_token": self.token, "full_name": name, "email": email,
                                              "password": password, "confirm": password, "consent": "1"})
        assert r.status_code == 302, r.get_data(as_text=True)[:500]
        self.recovery_code = re.search(r'data-recovery-code>([^<]+)<',
                                       self.client.get("/welcome").get_data(as_text=True)).group(1).strip()
        self.refresh_token()

    def refresh_token(self):
        self.token = csrf_from(self.client.get("/dashboard"))

    def post(self, path, data=None, **kw):
        data = dict(data or {})
        data.setdefault("csrf_token", self.token)
        return self.client.post(path, data=data, **kw)

    def api(self, path, payload=None):
        return self.client.post(path, json=payload or {}, headers={"X-CSRF-Token": self.token})

    def create_assessment(self, ref="S-001", **overrides) -> str:
        form = dict(VALID_FORM, student_ref=ref, **{k: str(v) for k, v in overrides.items()})
        r = self.post("/assessments/new", form)
        assert r.status_code == 302, r.get_data(as_text=True)[:400]
        return r.headers["Location"].rsplit("/", 1)[1]


@pytest.fixture()
def make_user(app):
    def factory(email="advisor@example.com", **kw):
        return Session(app, email, **kw)
    return factory
