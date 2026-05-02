"""Backend tests for GET /api/author/metrics fix (iteration_7)."""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
assert BASE_URL, "REACT_APP_BACKEND_URL must be set"

CREDS = {
    "author":  ("author2@test.com", "Test1234!"),
    "sponsor": ("testsponsor@mecenas.com", "Test1234!"),
    "admin":   ("admin2@test.com", "Test1234!"),
}


def _login(email, password):
    return requests.post(
        f"{BASE_URL}/api/auth/login",
        data={"username": email, "password": password},
        timeout=20,
    )


@pytest.fixture(scope="module")
def tokens():
    out = {}
    for k, (e, p) in CREDS.items():
        r = _login(e, p)
        if r.status_code == 200:
            out[k] = r.json().get("access_token")
    if not out.get("author"):
        pytest.skip("Author cannot log in")
    return out


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


# ============== Author metrics happy path ==============
@pytest.mark.parametrize("period", ["week", "month", "year", "all"])
def test_author_metrics_returns_200_with_full_payload(tokens, period):
    r = requests.get(
        f"{BASE_URL}/api/author/metrics",
        params={"period": period},
        headers=_auth(tokens["author"]),
        timeout=30,
    )
    assert r.status_code == 200, f"Expected 200 got {r.status_code}: {r.text}"
    data = r.json()
    # Structure assertions
    for key in ("summary", "timeline", "top_donors", "by_campaign", "by_category"):
        assert key in data, f"Missing key '{key}' in response"
    # Types
    assert isinstance(data["summary"], dict)
    assert isinstance(data["timeline"], list)
    assert isinstance(data["top_donors"], list)
    assert isinstance(data["by_campaign"], list)
    assert isinstance(data["by_category"], list)


def test_author_metrics_summary_fields(tokens):
    r = requests.get(
        f"{BASE_URL}/api/author/metrics",
        headers=_auth(tokens["author"]),
        timeout=30,
    )
    assert r.status_code == 200
    s = r.json()["summary"]
    for f in ("total_raised_brl", "total_donors", "total_donations",
              "active_campaigns", "completed_campaigns", "average_donation_brl"):
        assert f in s, f"Summary missing '{f}'"
        assert isinstance(s[f], (int, float))


# ============== Authorization guards ==============
def test_author_metrics_unauthorized_without_token():
    r = requests.get(f"{BASE_URL}/api/author/metrics", timeout=20)
    assert r.status_code in (401, 403)


def test_author_metrics_forbidden_for_sponsor(tokens):
    if "sponsor" not in tokens:
        pytest.skip("Sponsor login unavailable")
    r = requests.get(
        f"{BASE_URL}/api/author/metrics",
        headers=_auth(tokens["sponsor"]),
        timeout=20,
    )
    assert r.status_code == 403


# ============== Regression: matching suggestions still works ==============
def test_matching_suggestions_author(tokens):
    r = requests.get(
        f"{BASE_URL}/api/matching/suggestions",
        headers=_auth(tokens["author"]),
        timeout=20,
    )
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_matching_suggestions_sponsor(tokens):
    if "sponsor" not in tokens:
        pytest.skip("Sponsor login unavailable")
    r = requests.get(
        f"{BASE_URL}/api/matching/suggestions",
        headers=_auth(tokens["sponsor"]),
        timeout=20,
    )
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_health_ok():
    r = requests.get(f"{BASE_URL}/api/health", timeout=20)
    assert r.status_code == 200
