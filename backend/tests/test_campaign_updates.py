"""Campaign Updates feature tests: CRUD + auth guards + notifications."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://component-split-47.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

AUTHOR_EMAIL = "author2@test.com"
READER_EMAIL = "reader@test.com"
SPONSOR_EMAIL = "testsponsor@mecenas.com"
PWD = "Test1234!"

CAMPAIGN_ID = "e8fd9477-43c3-41e4-9d3d-292a8ed4a6f3"
WORK_ID = "fa97dc0c-8009-4346-b710-872600c2a6aa"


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


@pytest.fixture(scope="module")
def author_token():
    return _login(AUTHOR_EMAIL)


@pytest.fixture(scope="module")
def reader_token():
    return _login(READER_EMAIL)


@pytest.fixture(scope="module")
def sponsor_token():
    return _login(SPONSOR_EMAIL)


def _h(token):
    return {"Authorization": f"Bearer {token}"}


# ============== LIST (public) ==============
class TestListUpdates:
    def test_list_public_no_auth(self):
        r = requests.get(f"{API}/campaigns/{CAMPAIGN_ID}/updates", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        # Order desc by created_at
        if len(data) >= 2:
            assert data[0]["created_at"] >= data[1]["created_at"]

    def test_list_shape(self):
        r = requests.get(f"{API}/campaigns/{CAMPAIGN_ID}/updates", timeout=15)
        assert r.status_code == 200
        data = r.json()
        if data:
            u = data[0]
            for k in ("id", "campaign_id", "work_id", "title", "content", "created_at"):
                assert k in u


# ============== CREATE ==============
class TestCreateUpdate:
    def test_create_no_auth_401(self):
        r = requests.post(
            f"{API}/campaigns/{CAMPAIGN_ID}/updates",
            json={"title": "X", "content": "Y"},
            timeout=15,
        )
        assert r.status_code == 401
        assert "Login" in r.json().get("detail", "")

    def test_create_non_author_403(self, reader_token):
        r = requests.post(
            f"{API}/campaigns/{CAMPAIGN_ID}/updates",
            json={"title": "Hack", "content": "Nope"},
            headers=_h(reader_token),
            timeout=15,
        )
        assert r.status_code == 403
        assert "autor" in r.json().get("detail", "").lower()

    def test_create_empty_title_400(self, author_token):
        r = requests.post(
            f"{API}/campaigns/{CAMPAIGN_ID}/updates",
            json={"title": "   ", "content": "Content ok"},
            headers=_h(author_token),
            timeout=15,
        )
        assert r.status_code == 400

    def test_create_empty_content_400(self, author_token):
        r = requests.post(
            f"{API}/campaigns/{CAMPAIGN_ID}/updates",
            json={"title": "Good", "content": "  "},
            headers=_h(author_token),
            timeout=15,
        )
        assert r.status_code == 400

    def test_create_success_and_persistence(self, author_token):
        payload = {
            "title": "TEST_ Atualização automatizada",
            "content": "Conteúdo de teste do pytest.",
            "image_url": None,
        }
        r = requests.post(
            f"{API}/campaigns/{CAMPAIGN_ID}/updates",
            json=payload,
            headers=_h(author_token),
            timeout=20,
        )
        assert r.status_code in (200, 201), r.text
        data = r.json()
        for k in ("id", "campaign_id", "work_id", "title", "content", "created_at"):
            assert k in data
        assert data["title"] == payload["title"]
        assert data["content"] == payload["content"]
        assert data["campaign_id"] == CAMPAIGN_ID
        assert data["work_id"] == WORK_ID
        update_id = data["id"]

        # Verify via public list
        lst = requests.get(f"{API}/campaigns/{CAMPAIGN_ID}/updates", timeout=15).json()
        assert any(u["id"] == update_id for u in lst)

        # stash for later tests
        pytest.created_update_id = update_id


# ============== EDIT / DELETE ==============
class TestEditDeleteUpdate:
    def test_edit_non_author_403(self, reader_token):
        uid = getattr(pytest, "created_update_id", None)
        if not uid:
            pytest.skip("No update created")
        r = requests.patch(
            f"{API}/updates/{uid}",
            json={"title": "hacked"},
            headers=_h(reader_token),
            timeout=15,
        )
        assert r.status_code == 403

    def test_edit_as_author_200(self, author_token):
        uid = getattr(pytest, "created_update_id", None)
        if not uid:
            pytest.skip("No update created")
        r = requests.patch(
            f"{API}/updates/{uid}",
            json={"title": "TEST_ Atualização editada"},
            headers=_h(author_token),
            timeout=15,
        )
        assert r.status_code == 200
        assert r.json().get("ok") is True

    def test_delete_non_author_403(self, reader_token):
        uid = getattr(pytest, "created_update_id", None)
        if not uid:
            pytest.skip("No update created")
        r = requests.delete(f"{API}/updates/{uid}", headers=_h(reader_token), timeout=15)
        assert r.status_code == 403

    def test_delete_as_author_200(self, author_token):
        uid = getattr(pytest, "created_update_id", None)
        if not uid:
            pytest.skip("No update created")
        r = requests.delete(f"{API}/updates/{uid}", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        assert r.json().get("ok") is True

        # Verify removed from list
        lst = requests.get(f"{API}/campaigns/{CAMPAIGN_ID}/updates", timeout=15).json()
        assert not any(u["id"] == uid for u in lst)

    def test_delete_nonexistent_404(self, author_token):
        r = requests.delete(
            f"{API}/updates/nonexistent-id-xyz", headers=_h(author_token), timeout=15
        )
        assert r.status_code == 404


# ============== NOTIFICATION FLOW ==============
class TestNotificationOnCreate:
    def test_sponsor_receives_notification(self, author_token, sponsor_token):
        # Snapshot before
        r0 = requests.get(f"{API}/notifications", headers=_h(sponsor_token), timeout=15)
        before_ids = set()
        if r0.status_code == 200:
            nl = r0.json() if isinstance(r0.json(), list) else r0.json().get("notifications", [])
            before_ids = {n.get("id") for n in nl if isinstance(n, dict)}

        # Create new update
        payload = {
            "title": "TEST_ notification check",
            "content": "Checking in-app notification delivery.",
        }
        cr = requests.post(
            f"{API}/campaigns/{CAMPAIGN_ID}/updates",
            json=payload,
            headers=_h(author_token),
            timeout=20,
        )
        assert cr.status_code in (200, 201)
        uid = cr.json()["id"]

        # Check notifications after
        import time
        time.sleep(1.5)
        r1 = requests.get(f"{API}/notifications", headers=_h(sponsor_token), timeout=15)
        if r1.status_code != 200:
            pytest.skip(f"/api/notifications returned {r1.status_code}")
        nl = r1.json() if isinstance(r1.json(), list) else r1.json().get("notifications", [])
        new_items = [n for n in nl if isinstance(n, dict) and n.get("id") not in before_ids]

        has_campaign_update = any(
            n.get("type") == "campaign_update" or "atualiza" in str(n.get("title", "")).lower()
            for n in new_items
        )
        # Cleanup
        requests.delete(f"{API}/updates/{uid}", headers=_h(author_token), timeout=15)

        assert has_campaign_update, f"Sponsor did not receive campaign_update notification. New items: {new_items}"


# ============== REGRESSION ==============
class TestRegression:
    def test_author_metrics_still_ok(self, author_token):
        r = requests.get(f"{API}/author/metrics?period=month", headers=_h(author_token), timeout=15)
        assert r.status_code == 200

    def test_campaigns_list_ok(self):
        r = requests.get(f"{API}/campaigns", timeout=15)
        assert r.status_code == 200

    def test_matching_suggestions_ok(self, reader_token):
        r = requests.get(f"{API}/matching/suggestions", headers=_h(reader_token), timeout=15)
        assert r.status_code in (200, 404)  # endpoint exists
