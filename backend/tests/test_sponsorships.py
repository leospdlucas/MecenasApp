"""Sponsorships (Padrinho do Artista) feature tests: tiers CRUD + checkout + auth guards + stats."""
import os
import time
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


@pytest.fixture(scope="module")
def author_token():
    return _login(AUTHOR_EMAIL)


@pytest.fixture(scope="module")
def reader_token():
    return _login(READER_EMAIL)


@pytest.fixture(scope="module")
def sponsor_token():
    return _login(SPONSOR_EMAIL)


@pytest.fixture(scope="module")
def author_id(author_token):
    r = requests.get(f"{API}/auth/me", headers=_h(author_token), timeout=15)
    if r.status_code != 200:
        pytest.skip("Cannot fetch author /me")
    return r.json()["id"]


def _h(token):
    return {"Authorization": f"Bearer {token}"}


# ============== TIER CRUD ==============
class TestTierCRUD:
    def test_create_tier_no_auth_401(self):
        r = requests.post(f"{API}/me/tiers", json={
            "name": "X", "price_brl_monthly": 1000, "description": "Y"
        }, timeout=15)
        assert r.status_code == 401

    def test_create_tier_non_author_403(self, reader_token):
        r = requests.post(f"{API}/me/tiers", json={
            "name": "X", "price_brl_monthly": 1000, "description": "Y"
        }, headers=_h(reader_token), timeout=15)
        assert r.status_code == 403

    def test_create_tier_low_price_400(self, author_token):
        r = requests.post(f"{API}/me/tiers", json={
            "name": "Cheap", "price_brl_monthly": 100, "description": "too low"
        }, headers=_h(author_token), timeout=15)
        assert r.status_code == 400
        assert "500" in r.json().get("detail", "") or "5,00" in r.json().get("detail", "")

    def test_create_tier_empty_name_400(self, author_token):
        r = requests.post(f"{API}/me/tiers", json={
            "name": "   ", "price_brl_monthly": 1000, "description": "ok"
        }, headers=_h(author_token), timeout=15)
        assert r.status_code == 400

    def test_create_tier_empty_desc_400(self, author_token):
        r = requests.post(f"{API}/me/tiers", json={
            "name": "Ok", "price_brl_monthly": 1000, "description": "  "
        }, headers=_h(author_token), timeout=15)
        assert r.status_code == 400

    def test_create_tier_success(self, author_token):
        payload = {
            "name": "TEST_ Pytest Tier",
            "price_brl_monthly": 1500,
            "description": "Tier criado via pytest",
            "perks": ["Acesso ao Discord", "Wallpapers"],
            "sort_order": 99,
        }
        r = requests.post(f"{API}/me/tiers", json=payload, headers=_h(author_token), timeout=15)
        assert r.status_code == 201, r.text
        data = r.json()
        for k in ("id", "author_id", "name", "price_brl_monthly", "description", "perks", "stripe_price_id", "is_active"):
            assert k in data
        assert data["name"] == payload["name"]
        assert data["price_brl_monthly"] == 1500
        assert data["is_active"] is True
        assert data["stripe_price_id"].startswith("price_")  # mock or real
        pytest.created_tier_id = data["id"]

    def test_list_author_tiers_public(self, author_token, author_id):
        r = requests.get(f"{API}/authors/{author_id}/tiers", timeout=15)
        assert r.status_code == 200
        tiers = r.json()
        assert isinstance(tiers, list)
        ids = [t["id"] for t in tiers]
        uid = getattr(pytest, "created_tier_id", None)
        if uid:
            assert uid in ids
        # all is_active
        for t in tiers:
            assert t.get("is_active") is True

    def test_edit_tier_non_owner_403(self, reader_token):
        uid = getattr(pytest, "created_tier_id", None)
        if not uid:
            pytest.skip("No tier")
        r = requests.patch(f"{API}/me/tiers/{uid}", json={"name": "hacked"},
                           headers=_h(reader_token), timeout=15)
        assert r.status_code == 403

    def test_edit_tier_success(self, author_token):
        uid = getattr(pytest, "created_tier_id", None)
        if not uid:
            pytest.skip("No tier")
        r = requests.patch(f"{API}/me/tiers/{uid}", json={"description": "TEST_ updated desc"},
                           headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        assert r.json().get("ok") is True

    def test_edit_tier_404(self, author_token):
        r = requests.patch(f"{API}/me/tiers/nonexistent-xyz",
                           json={"name": "x"}, headers=_h(author_token), timeout=15)
        assert r.status_code == 404

    def test_delete_tier_non_owner_403(self, reader_token):
        uid = getattr(pytest, "created_tier_id", None)
        if not uid:
            pytest.skip("No tier")
        r = requests.delete(f"{API}/me/tiers/{uid}", headers=_h(reader_token), timeout=15)
        assert r.status_code == 403

    def test_delete_tier_deactivates(self, author_token, author_id):
        uid = getattr(pytest, "created_tier_id", None)
        if not uid:
            pytest.skip("No tier")
        r = requests.delete(f"{API}/me/tiers/{uid}", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        # Should no longer appear in public list (filters is_active=True)
        tiers = requests.get(f"{API}/authors/{author_id}/tiers", timeout=15).json()
        assert all(t["id"] != uid for t in tiers)


# ============== SPONSORSHIP CHECKOUT (DEV MODE) ==============
class TestSponsorshipCheckout:
    @pytest.fixture(scope="class")
    def fresh_tier_id(self, author_token):
        r = requests.post(f"{API}/me/tiers", json={
            "name": "TEST_ Checkout Tier",
            "price_brl_monthly": 2000,
            "description": "para teste de checkout",
        }, headers=_h(author_token), timeout=15)
        if r.status_code != 201:
            pytest.skip(f"could not create tier: {r.text}")
        return r.json()["id"]

    def test_checkout_no_auth_401(self, fresh_tier_id):
        r = requests.post(f"{API}/sponsorships/checkout", json={
            "tier_id": fresh_tier_id, "origin_url": BASE_URL
        }, timeout=15)
        assert r.status_code == 401

    def test_checkout_tier_not_found(self, sponsor_token):
        r = requests.post(f"{API}/sponsorships/checkout", json={
            "tier_id": "nonexistent-tier", "origin_url": BASE_URL
        }, headers=_h(sponsor_token), timeout=15)
        assert r.status_code == 404

    def test_checkout_self_sponsor_400(self, author_token, fresh_tier_id):
        r = requests.post(f"{API}/sponsorships/checkout", json={
            "tier_id": fresh_tier_id, "origin_url": BASE_URL
        }, headers=_h(author_token), timeout=15)
        assert r.status_code == 400
        assert "patrocinar" in r.json().get("detail", "").lower() or "si mesmo" in r.json().get("detail", "").lower()

    def test_checkout_success_dev_mode(self, sponsor_token, fresh_tier_id):
        r = requests.post(f"{API}/sponsorships/checkout", json={
            "tier_id": fresh_tier_id, "origin_url": BASE_URL
        }, headers=_h(sponsor_token), timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("url", "session_id", "sponsorship_id"):
            assert k in data
        assert data.get("dev_mode") is True
        assert data["session_id"].startswith("sub_dev_")
        pytest.dev_sponsorship_id = data["sponsorship_id"]

    def test_my_sponsorships_lists_active(self, sponsor_token):
        sid = getattr(pytest, "dev_sponsorship_id", None)
        if not sid:
            pytest.skip("no sponsorship created")
        r = requests.get(f"{API}/sponsorships/me", headers=_h(sponsor_token), timeout=15)
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        match = next((s for s in items if s["id"] == sid), None)
        assert match is not None
        assert match["status"] == "ACTIVE"
        # hydrate: tier + author
        assert "tier" in match and match["tier"] is not None
        assert "author" in match and match["author"] is not None

    def test_author_sees_new_sponsor_notification(self, author_token):
        # Notification was created by checkout above
        r = requests.get(f"{API}/notifications", headers=_h(author_token), timeout=15)
        if r.status_code != 200:
            pytest.skip("/api/notifications unavailable")
        nl = r.json() if isinstance(r.json(), list) else r.json().get("notifications", [])
        has_new_sponsor = any(
            (n.get("type") == "new_sponsor") or "padrinho" in str(n.get("title", "")).lower()
            for n in nl if isinstance(n, dict)
        )
        assert has_new_sponsor

    def test_my_patrons_endpoint(self, author_token):
        r = requests.get(f"{API}/me/sponsors", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        # ACTIVE sponsorships only
        for s in items:
            assert s["status"] in ("ACTIVE", "PAST_DUE")
            assert "sponsor" in s
            assert "tier" in s

    def test_sponsorship_stats(self, author_token):
        r = requests.get(f"{API}/me/sponsorship-stats", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ("active_patrons", "mrr_brl", "total_received_brl", "annual_run_rate_brl"):
            assert k in data
        assert isinstance(data["active_patrons"], int)
        assert data["active_patrons"] >= 1
        assert data["mrr_brl"] >= 2000
        assert data["annual_run_rate_brl"] == data["mrr_brl"] * 12

    def test_my_patrons_non_author_403(self, reader_token):
        r = requests.get(f"{API}/me/sponsors", headers=_h(reader_token), timeout=15)
        assert r.status_code == 403

    def test_stats_non_author_403(self, reader_token):
        r = requests.get(f"{API}/me/sponsorship-stats", headers=_h(reader_token), timeout=15)
        assert r.status_code == 403


# ============== CANCEL ==============
class TestCancelSponsorship:
    def test_cancel_no_auth_401(self):
        sid = getattr(pytest, "dev_sponsorship_id", "anything")
        r = requests.delete(f"{API}/sponsorships/{sid}", timeout=15)
        assert r.status_code == 401

    def test_cancel_other_user_403(self, reader_token):
        sid = getattr(pytest, "dev_sponsorship_id", None)
        if not sid:
            pytest.skip("no sponsorship")
        r = requests.delete(f"{API}/sponsorships/{sid}",
                            headers=_h(reader_token), timeout=15)
        assert r.status_code == 403

    def test_cancel_404(self, sponsor_token):
        r = requests.delete(f"{API}/sponsorships/nonexistent-xyz",
                            headers=_h(sponsor_token), timeout=15)
        assert r.status_code == 404

    def test_cancel_success(self, sponsor_token):
        sid = getattr(pytest, "dev_sponsorship_id", None)
        if not sid:
            pytest.skip("no sponsorship")
        r = requests.delete(f"{API}/sponsorships/{sid}",
                            headers=_h(sponsor_token), timeout=15)
        assert r.status_code == 200
        assert r.json().get("ok") is True

        # Verify status persisted
        items = requests.get(f"{API}/sponsorships/me", headers=_h(sponsor_token), timeout=15).json()
        match = next((s for s in items if s["id"] == sid), None)
        assert match is not None
        assert match["status"] == "CANCELED"


# ============== WEBHOOK ==============
class TestWebhook:
    def test_webhook_endpoint_accepts_post(self):
        # invoking with simple no-op event should be ok (endpoint is open)
        r = requests.post(f"{API}/webhooks/stripe-subscriptions", json={
            "type": "invoice.paid",
            "data": {"object": {"subscription": "sub_does_not_exist", "id": "in_x", "amount_paid": 0}}
        }, timeout=15)
        assert r.status_code == 200
        assert r.json().get("ok") is True


# ============== REGRESSION ==============
class TestRegression:
    def test_campaigns_list_ok(self):
        r = requests.get(f"{API}/campaigns", timeout=15)
        assert r.status_code == 200

    def test_works_list_ok(self):
        r = requests.get(f"{API}/works", timeout=15)
        assert r.status_code == 200

    def test_author_metrics_ok(self, author_token):
        r = requests.get(f"{API}/author/metrics?period=month", headers=_h(author_token), timeout=15)
        assert r.status_code == 200

    def test_matching_suggestions_ok(self, reader_token):
        r = requests.get(f"{API}/matching/suggestions", headers=_h(reader_token), timeout=15)
        assert r.status_code in (200, 404)
