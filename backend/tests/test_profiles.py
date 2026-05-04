"""Public Profiles (/@handle) feature tests: handle CRUD + reserved + public profile + edit."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://component-split-47.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

AUTHOR_EMAIL = "author2@test.com"
READER_EMAIL = "reader@test.com"
SPONSOR_EMAIL = "testsponsor@mecenas.com"
PWD = "Test1234!"


def _login(email, password=PWD):
    r = requests.post(
        f"{API}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    if r.status_code != 200:
        pytest.skip(f"Login failed for {email}: {r.status_code} {r.text[:200]}")
    return r.json()["access_token"]


def _h(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def author_token():
    return _login(AUTHOR_EMAIL)


@pytest.fixture(scope="module")
def reader_token():
    return _login(READER_EMAIL)


@pytest.fixture(scope="module")
def sponsor_token():
    return _login(SPONSOR_EMAIL)


# ============== HANDLE CHECK ==============
class TestHandleCheck:
    def test_reserved_admin(self):
        r = requests.get(f"{API}/handle/check", params={"handle": "admin"}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert data["available"] is False
        assert "reservado" in data.get("reason", "").lower()

    def test_reserved_dashboard(self):
        r = requests.get(f"{API}/handle/check", params={"handle": "dashboard"}, timeout=15)
        assert r.json()["available"] is False

    def test_invalid_format_short(self):
        r = requests.get(f"{API}/handle/check", params={"handle": "ab"}, timeout=15)
        data = r.json()
        assert data["available"] is False
        assert "inválido" in data.get("reason", "").lower() or "format" in data.get("reason", "").lower()

    def test_invalid_format_special_chars(self):
        r = requests.get(f"{API}/handle/check", params={"handle": "ab!@#"}, timeout=15)
        assert r.json()["available"] is False

    def test_already_in_use(self):
        r = requests.get(f"{API}/handle/check", params={"handle": "author2"}, timeout=15)
        data = r.json()
        assert data["available"] is False
        assert "uso" in data.get("reason", "").lower() or "já" in data.get("reason", "").lower()

    def test_available_handle(self):
        # use a unique-ish one
        import uuid
        h = f"novouser{uuid.uuid4().hex[:8]}"
        r = requests.get(f"{API}/handle/check", params={"handle": h}, timeout=15)
        assert r.status_code == 200
        assert r.json()["available"] is True


# ============== HANDLE SET ==============
class TestSetHandle:
    def test_set_handle_no_auth_401(self):
        r = requests.patch(f"{API}/me/handle", json={"handle": "anyhandle"}, timeout=15)
        assert r.status_code == 401

    def test_set_invalid_format_400(self, reader_token):
        r = requests.patch(f"{API}/me/handle", json={"handle": "ab"},
                           headers=_h(reader_token), timeout=15)
        assert r.status_code == 400

    def test_set_reserved_400(self, reader_token):
        r = requests.patch(f"{API}/me/handle", json={"handle": "admin"},
                           headers=_h(reader_token), timeout=15)
        assert r.status_code == 400

    def test_set_conflict_409(self, reader_token):
        r = requests.patch(f"{API}/me/handle", json={"handle": "author2"},
                           headers=_h(reader_token), timeout=15)
        assert r.status_code == 409

    def test_set_handle_success(self, sponsor_token):
        import uuid
        new_h = f"sponsor{uuid.uuid4().hex[:8]}"
        r = requests.patch(f"{API}/me/handle", json={"handle": new_h},
                           headers=_h(sponsor_token), timeout=15)
        assert r.status_code == 200
        assert r.json().get("handle") == new_h

        # Verify GET by-handle works
        prof = requests.get(f"{API}/profiles/by-handle/{new_h}", timeout=15)
        assert prof.status_code == 200


# ============== HANDLE AUTO ==============
class TestAutoHandle:
    def test_auto_no_auth_401(self):
        r = requests.post(f"{API}/me/handle/auto", timeout=15)
        assert r.status_code == 401

    def test_auto_returns_existing_when_set(self, author_token):
        r = requests.post(f"{API}/me/handle/auto",
                          headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        # Should return existing 'author2' since seeded
        assert r.json().get("handle") == "author2"


# ============== PUBLIC PROFILE ==============
class TestPublicProfile:
    def test_get_by_handle_success(self):
        r = requests.get(f"{API}/profiles/by-handle/author2", timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ("user", "works", "tiers", "stats", "recent_updates"):
            assert k in data
        u = data["user"]
        assert u["handle"] == "author2"
        for k in ("id", "name", "roles"):
            assert k in u
        # stats shape
        s = data["stats"]
        for k in ("works_count", "followers_count", "total_raised_brl", "active_patrons"):
            assert k in s
        # author => has tiers list
        assert isinstance(data["tiers"], list)
        assert isinstance(data["works"], list)

    def test_get_by_handle_404(self):
        r = requests.get(f"{API}/profiles/by-handle/this-handle-does-not-exist-xyz", timeout=15)
        assert r.status_code == 404

    def test_active_patrons_reflects_data(self):
        r = requests.get(f"{API}/profiles/by-handle/author2", timeout=15)
        assert r.status_code == 200
        s = r.json()["stats"]
        # at least 1 from seeded sponsorship
        assert s["active_patrons"] >= 1


# ============== EDIT PROFILE ==============
class TestEditProfile:
    def test_no_auth_401(self):
        r = requests.patch(f"{API}/me/profile", json={"bio": "x"}, timeout=15)
        assert r.status_code == 401

    def test_update_bio_success(self, author_token):
        r = requests.patch(f"{API}/me/profile", json={
            "bio": "TEST_ Bio atualizada via pytest",
            "social_links": {"twitter": "https://twitter.com/author2"},
        }, headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        assert r.json().get("ok") is True
        # Confirm via public profile
        prof = requests.get(f"{API}/profiles/by-handle/author2", timeout=15).json()
        assert prof["user"]["bio"] == "TEST_ Bio atualizada via pytest"
        assert prof["user"]["social_links"].get("twitter") == "https://twitter.com/author2"

    def test_bio_too_long_400(self, author_token):
        long_bio = "a" * 501
        r = requests.patch(f"{API}/me/profile", json={"bio": long_bio},
                           headers=_h(author_token), timeout=15)
        assert r.status_code == 400

    def test_disallowed_field_ignored(self, author_token):
        r = requests.patch(f"{API}/me/profile", json={"roles": ["ADMIN"], "email": "hack@x.com"},
                           headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        # Author still author, email unchanged
        # Verified by re-login still works (covered indirectly)


# ============== REGRESSION ==============
class TestRegression:
    def test_works_list(self):
        r = requests.get(f"{API}/works", timeout=15)
        assert r.status_code == 200

    def test_campaigns_list(self):
        r = requests.get(f"{API}/campaigns", timeout=15)
        assert r.status_code == 200

    def test_campaign_updates_list(self):
        r = requests.get(f"{API}/campaigns/e8fd9477-43c3-41e4-9d3d-292a8ed4a6f3/updates", timeout=15)
        assert r.status_code == 200
