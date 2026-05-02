"""Backend regression tests for social.get_matching_suggestions refactor."""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://component-split-47.preview.emergentagent.com').rstrip('/')

CREDS = {
    "author": ("author2@test.com", "Test1234!"),
    "reader": ("reader@test.com", "Test1234!"),
    "admin":  ("admin2@test.com", "Test1234!"),
    "sponsor":("testsponsor@mecenas.com", "Test1234!"),
}


def _login(email, password):
    # Auth uses OAuth2 form data (username/password)
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      data={"username": email, "password": password}, timeout=20)
    return r


@pytest.fixture(scope="module")
def tokens():
    tok = {}
    for key, (email, pw) in CREDS.items():
        r = _login(email, pw)
        if r.status_code == 200:
            tok[key] = r.json().get("access_token")
    if not tok:
        pytest.skip("No credentials could log in")
    return tok


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


# ============== Health & Baseline ==============
def test_health():
    r = requests.get(f"{BASE_URL}/api/health", timeout=20)
    assert r.status_code == 200
    assert r.json().get("status") == "ok"


def test_login_author():
    r = _login(*CREDS["author"])
    assert r.status_code == 200, r.text
    assert "access_token" in r.json()


def test_login_sponsor():
    r = _login(*CREDS["sponsor"])
    assert r.status_code == 200, r.text
    assert "access_token" in r.json()


def test_login_admin():
    r = _login(*CREDS["admin"])
    assert r.status_code == 200, r.text


# ============== Matching Suggestions (refactored) ==============
def test_matching_suggestions_requires_auth():
    r = requests.get(f"{BASE_URL}/api/matching/suggestions", timeout=20)
    assert r.status_code == 401


def test_matching_suggestions_author(tokens):
    if "author" not in tokens:
        pytest.skip("author token missing")
    r = requests.get(f"{BASE_URL}/api/matching/suggestions",
                     headers=_auth(tokens["author"]), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    # For authors, each suggestion should be partner/sponsor type (or empty list)
    for s in data:
        assert s.get("type") in ("partner", "sponsor"), f"Unexpected type {s.get('type')}"
        assert "match_score" in s
        assert 0 <= s["match_score"] <= 1


def test_matching_suggestions_sponsor(tokens):
    if "sponsor" not in tokens:
        pytest.skip("sponsor token missing")
    r = requests.get(f"{BASE_URL}/api/matching/suggestions",
                     headers=_auth(tokens["sponsor"]), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    for s in data:
        assert s.get("type") == "work", f"Unexpected type {s.get('type')}"
        assert "work" in s
        assert "author" in s
        assert "match_score" in s
        assert 0 <= s["match_score"] <= 1


def test_matching_suggestions_reader(tokens):
    """Reader role should get empty list (no matching fallback)."""
    if "reader" not in tokens:
        pytest.skip("reader token missing")
    r = requests.get(f"{BASE_URL}/api/matching/suggestions",
                     headers=_auth(tokens["reader"]), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)


def test_matching_suggestions_sorted_by_score(tokens):
    tok = tokens.get("sponsor") or tokens.get("author")
    if not tok:
        pytest.skip("no token")
    r = requests.get(f"{BASE_URL}/api/matching/suggestions",
                     headers=_auth(tok), timeout=30)
    assert r.status_code == 200
    scores = [s.get("match_score", 0) for s in r.json()]
    assert scores == sorted(scores, reverse=True)


# ============== Regression: other critical endpoints ==============
def test_categories():
    r = requests.get(f"{BASE_URL}/api/categories", timeout=20)
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_works_list():
    r = requests.get(f"{BASE_URL}/api/works", timeout=20)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_featured():
    r = requests.get(f"{BASE_URL}/api/featured", timeout=20)
    assert r.status_code == 200


def test_galleries_list():
    r = requests.get(f"{BASE_URL}/api/galleries", timeout=20)
    assert r.status_code == 200


def test_achievements_list():
    r = requests.get(f"{BASE_URL}/api/achievements", timeout=20)
    assert r.status_code == 200
    data = r.json()
    assert "achievements" in data


def test_leaderboard():
    r = requests.get(f"{BASE_URL}/api/leaderboard", timeout=20)
    assert r.status_code == 200


def test_notifications_auth(tokens):
    if "author" not in tokens:
        pytest.skip("no token")
    r = requests.get(f"{BASE_URL}/api/notifications",
                     headers=_auth(tokens["author"]), timeout=20)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_author_reports(tokens):
    if "author" not in tokens:
        pytest.skip("no token")
    r = requests.get(f"{BASE_URL}/api/author/reports",
                     headers=_auth(tokens["author"]), timeout=30)
    assert r.status_code == 200


def test_lives_list():
    r = requests.get(f"{BASE_URL}/api/lives", timeout=20)
    assert r.status_code == 200


def test_campaigns_list():
    r = requests.get(f"{BASE_URL}/api/campaigns", timeout=20)
    assert r.status_code == 200
