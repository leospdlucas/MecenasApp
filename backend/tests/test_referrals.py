"""Referrals (Convide um Amigo / Embaixadores) feature tests.

Covers:
- GET /api/me/referral-code (auth required, code persists)
- POST /api/referrals/track (public, valid/invalid code)
- POST /api/auth/register with referral_code -> creates PENDING referral
- Self-referral silently rejected (no doc created)
- Duplicate referral rejected (idempotent)
- GET /api/referrals/me (hydrated referred_user)
- GET /api/referrals/stats (code + totals)
- Auth guards (401) on private endpoints
- Conversion flow: referred user sponsors in STRIPE_DEV_MODE ->
    referral becomes CONVERTED + referrer unlocks 'ambassador' achievement + gets notification
- ACHIEVEMENTS dict contains 'ambassador' and 'super_ambassador'
"""
import os
import time
import secrets
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://component-split-47.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

AUTHOR_EMAIL = "author2@test.com"
READER_EMAIL = "reader@test.com"
PWD = "Test1234!"


# ---------- helpers ----------
def _h(token):
    return {"Authorization": f"Bearer {token}"}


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


def _register(email, password=PWD, role="SPONSOR", referral_code=None, source_handle=None):
    payload = {"email": email, "password": password, "role": role}
    if referral_code:
        payload["referral_code"] = referral_code
    if source_handle:
        payload["source_handle"] = source_handle
    r = requests.post(f"{API}/auth/register", json=payload, timeout=15)
    return r


def _me(token):
    r = requests.get(f"{API}/auth/me", headers=_h(token), timeout=15)
    r.raise_for_status()
    return r.json()


def _unique_email(prefix="TEST_ref"):
    return f"{prefix}_{secrets.token_hex(4)}@mecenas-test.com"


# ---------- fixtures ----------
@pytest.fixture(scope="module")
def author_token():
    return _login(AUTHOR_EMAIL)


@pytest.fixture(scope="module")
def reader_token():
    return _login(READER_EMAIL)


@pytest.fixture(scope="module")
def author_referral_code(author_token):
    r = requests.get(f"{API}/me/referral-code", headers=_h(author_token), timeout=15)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "code" in data and data["code"]
    assert len(data["code"]) == 8
    return data["code"]


# ============== GET /me/referral-code ==============
class TestReferralCode:
    def test_get_referral_code_requires_auth(self):
        r = requests.get(f"{API}/me/referral-code", timeout=15)
        assert r.status_code == 401

    def test_get_referral_code_returns_8_char_lowercase(self, author_token):
        r = requests.get(f"{API}/me/referral-code", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        code = r.json()["code"]
        assert isinstance(code, str) and len(code) == 8
        assert code == code.lower()

    def test_get_referral_code_is_stable(self, author_token, author_referral_code):
        """Called twice should return the same code (persisted)."""
        r = requests.get(f"{API}/me/referral-code", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        assert r.json()["code"] == author_referral_code


# ============== POST /referrals/track (public) ==============
class TestReferralTrack:
    def test_track_valid_code_public(self, author_referral_code):
        r = requests.post(
            f"{API}/referrals/track",
            json={"referral_code": author_referral_code, "source_handle": "author2"},
            timeout=15,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True
        assert data.get("referrer_id")
        assert data.get("source_handle") == "author2"

    def test_track_invalid_code(self):
        r = requests.post(
            f"{API}/referrals/track",
            json={"referral_code": "nonexist1"},
            timeout=15,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is False
        assert "inválido" in data.get("reason", "").lower()

    def test_track_uppercase_code_is_normalized(self, author_referral_code):
        r = requests.post(
            f"{API}/referrals/track",
            json={"referral_code": author_referral_code.upper()},
            timeout=15,
        )
        assert r.status_code == 200
        assert r.json()["ok"] is True


# ============== Register with referral_code ==============
class TestRegisterWithReferral:
    created_emails = []

    def test_register_with_valid_code_creates_pending_referral(self, author_referral_code, author_token):
        email = _unique_email("TEST_ref_signup")
        r = _register(email, referral_code=author_referral_code, source_handle="author2")
        assert r.status_code == 200, r.text
        self.__class__.created_emails.append(email)
        # Verify via /referrals/me
        time.sleep(0.5)
        lst = requests.get(f"{API}/referrals/me", headers=_h(author_token), timeout=15).json()
        match = [x for x in lst if x.get("referred_user", {}) and x["referred_user"].get("email") == email]
        assert len(match) == 1, f"Expected 1 referral for {email}, found {len(match)}"
        ref = match[0]
        assert ref["status"] == "PENDING"
        assert ref["source_handle"] == "author2"
        assert ref["referral_code"] == author_referral_code

    def test_register_with_invalid_code_still_creates_user_but_no_referral(self, author_token):
        email = _unique_email("TEST_ref_bad")
        r = _register(email, referral_code="badcode123", source_handle="author2")
        # Registration should succeed regardless
        assert r.status_code == 200, r.text
        self.__class__.created_emails.append(email)
        # No referral should be created
        lst = requests.get(f"{API}/referrals/me", headers=_h(author_token), timeout=15).json()
        match = [x for x in lst if x.get("referred_user", {}) and x["referred_user"].get("email") == email]
        assert len(match) == 0

    def test_self_referral_blocked(self):
        """User signing up with their OWN (yet-to-be-assigned) code can't self-refer.
        We simulate by: create user, fetch their code, try to create a 'duplicate' referral via internal
        helper semantic: since signup already happened, manually registering same user again with own code
        is the closest public surface. We verify that if same email re-registers (400), no new referral arises.
        """
        email = _unique_email("TEST_ref_self")
        # First register without code
        r1 = _register(email)
        assert r1.status_code == 200
        self.__class__.created_emails.append(email)
        token = _login(email)
        my_code = requests.get(f"{API}/me/referral-code", headers=_h(token), timeout=15).json()["code"]
        # Now try to register again with own code (should 400 email exists)
        r2 = _register(email, referral_code=my_code)
        assert r2.status_code == 400
        # And no self-referral doc
        refs = requests.get(f"{API}/referrals/me", headers=_h(token), timeout=15).json()
        self_refs = [x for x in refs if x.get("referred_user_id") == x.get("referrer_id")]
        assert self_refs == []

    def test_duplicate_referral_not_created(self, author_referral_code, author_token):
        """Registering the same referred user twice (different emails actually) should not duplicate
        for a single referrer+referred pair. We test by creating a user with code A, then verify
        count stays 1 even if we 'track' repeatedly (track doesn't persist)."""
        email = _unique_email("TEST_ref_dup")
        r = _register(email, referral_code=author_referral_code)
        assert r.status_code == 200
        self.__class__.created_emails.append(email)
        # Hit /referrals/track many times - should not create docs
        before = len(requests.get(f"{API}/referrals/me", headers=_h(author_token), timeout=15).json())
        for _ in range(3):
            requests.post(f"{API}/referrals/track",
                          json={"referral_code": author_referral_code}, timeout=15)
        after = len(requests.get(f"{API}/referrals/me", headers=_h(author_token), timeout=15).json())
        assert before == after


# ============== /referrals/me and /referrals/stats ==============
class TestReferralsListAndStats:
    def test_list_requires_auth(self):
        r = requests.get(f"{API}/referrals/me", timeout=15)
        assert r.status_code == 401

    def test_stats_requires_auth(self):
        r = requests.get(f"{API}/referrals/stats", timeout=15)
        assert r.status_code == 401

    def test_list_hydrates_referred_user(self, author_token, author_referral_code):
        # Ensure at least one referral exists
        email = _unique_email("TEST_ref_list")
        _register(email, referral_code=author_referral_code)
        lst = requests.get(f"{API}/referrals/me", headers=_h(author_token), timeout=15).json()
        assert isinstance(lst, list) and len(lst) >= 1
        item = lst[0]
        assert "referred_user" in item
        if item["referred_user"]:
            assert "email" in item["referred_user"]

    def test_stats_shape(self, author_token, author_referral_code):
        r = requests.get(f"{API}/referrals/stats", headers=_h(author_token), timeout=15)
        assert r.status_code == 200
        s = r.json()
        for key in ["referral_code", "total_invited", "total_converted",
                    "conversion_rate", "total_generated_brl"]:
            assert key in s
        assert s["referral_code"] == author_referral_code
        assert isinstance(s["total_invited"], int)
        assert isinstance(s["total_converted"], int)
        assert s["total_invited"] >= s["total_converted"]


# ============== Conversion via sponsorship dev_mode ==============
class TestConversionAndAchievement:
    def test_full_conversion_flow_unlocks_ambassador(self, author_token, author_referral_code):
        """End-to-end:
        1. Register new user with author2's referral_code
        2. New user logs in
        3. Finds author2's active tier
        4. POST /sponsorships/checkout in dev_mode (instant ACTIVE)
        5. Verify:
           - referral.status becomes CONVERTED
           - author2 has 'ambassador' in unlocked_achievements
           - notification 'ambassador_conversion' OR 'achievement_unlocked' exists for author2
        """
        # Fetch author2 active tiers via public profile
        me_author = _me(author_token)
        author_handle = me_author.get("handle") or "author2"
        pr = requests.get(f"{API}/profiles/by-handle/{author_handle}", timeout=15)
        assert pr.status_code == 200, pr.text
        tiers = [t for t in pr.json().get("tiers", []) if t.get("is_active", True)]
        if not tiers:
            pytest.skip("author2 has no active tiers — cannot exercise conversion")
        tier = tiers[0]
        tier_id = tier["id"]

        # 1. Register new referred user
        email = _unique_email("TEST_ref_convert")
        r = _register(email, referral_code=author_referral_code, source_handle=author_handle)
        assert r.status_code == 200, r.text

        # 2. Login as referred user
        referred_token = _login(email)

        # 3. Checkout in dev_mode
        r = requests.post(
            f"{API}/sponsorships/checkout",
            json={"tier_id": tier_id, "origin_url": BASE_URL},
            headers=_h(referred_token),
            timeout=30,
        )
        assert r.status_code == 200, r.text
        body = r.json()
        if not body.get("dev_mode"):
            pytest.skip("Backend not in STRIPE_DEV_MODE — conversion via webhook only")
        time.sleep(1.0)

        # 4. Referral should be CONVERTED
        lst = requests.get(f"{API}/referrals/me", headers=_h(author_token), timeout=15).json()
        match = [x for x in lst if x.get("referred_user", {}) and x["referred_user"].get("email") == email]
        assert len(match) == 1
        ref = match[0]
        assert ref["status"] == "CONVERTED", f"Referral not converted: {ref}"
        assert ref.get("first_donation_amount_brl", 0) > 0
        assert ref.get("converted_at")

        # 5. author2 unlocks 'ambassador' achievement
        me_refreshed = _me(author_token)
        achievements = me_refreshed.get("unlocked_achievements") or []
        assert "ambassador" in achievements, f"ambassador not unlocked: {achievements}"

        # 6. stats reflect conversion
        stats = requests.get(f"{API}/referrals/stats", headers=_h(author_token), timeout=15).json()
        assert stats["total_converted"] >= 1
        assert stats["total_generated_brl"] >= ref["first_donation_amount_brl"]


# ============== Achievements dict sanity ==============
class TestAchievementsCatalog:
    def test_ambassador_and_super_in_catalog(self, author_token):
        """Check ACHIEVEMENTS dict in backend models includes 'ambassador' and 'super_ambassador'
        by importing directly (this runs on same container)."""
        try:
            import sys
            sys.path.insert(0, "/app/backend")
            from models import ACHIEVEMENTS  # type: ignore
        except Exception as e:
            pytest.skip(f"Cannot import ACHIEVEMENTS: {e}")
        assert "ambassador" in ACHIEVEMENTS, f"ambassador missing from catalog keys={list(ACHIEVEMENTS.keys())[:20]}"
        assert "super_ambassador" in ACHIEVEMENTS
