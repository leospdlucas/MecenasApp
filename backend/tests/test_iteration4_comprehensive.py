"""
Comprehensive test suite for Mecenas Platform - Iteration 4
Tests: Health, Auth, Categories, Works, Featured, Comments, Reports, Matching, Notifications, PWA
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from review request
TEST_AUTHOR_EMAIL = "author2@test.com"
TEST_AUTHOR_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
TEST_READER_EMAIL = "reader@test.com"
TEST_READER_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
TEST_ADMIN_EMAIL = "admin2@test.com"
TEST_ADMIN_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
TEST_SPONSOR_EMAIL = "testsponsor@mecenas.com"
TEST_SPONSOR_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
TEST_WORK_ID = "fa97dc0c-8009-4346-b710-872600c2a6aa"


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def author_token(api_client):
    """Get author authentication token"""
    response = api_client.post(
        f"{BASE_URL}/api/auth/login",
        data={"username": TEST_AUTHOR_EMAIL, "password": TEST_AUTHOR_PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Author authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def reader_token(api_client):
    """Get reader authentication token"""
    response = api_client.post(
        f"{BASE_URL}/api/auth/login",
        data={"username": TEST_READER_EMAIL, "password": TEST_READER_PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Reader authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def admin_token(api_client):
    """Get admin authentication token"""
    response = api_client.post(
        f"{BASE_URL}/api/auth/login",
        data={"username": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Admin authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def sponsor_token(api_client):
    """Get sponsor authentication token"""
    response = api_client.post(
        f"{BASE_URL}/api/auth/login",
        data={"username": TEST_SPONSOR_EMAIL, "password": TEST_SPONSOR_PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Sponsor authentication failed: {response.status_code} - {response.text}")


# ============== HEALTH CHECK ==============
class TestHealthCheck:
    """Health check endpoint tests"""

    def test_health_returns_ok(self, api_client):
        """GET /api/health - should return ok status"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("status") == "ok", "Status should be 'ok'"
        assert data.get("service") == "mecenas-api", "Service should be 'mecenas-api'"
        print("Health check passed")


# ============== AUTHENTICATION ==============
class TestAuthentication:
    """Authentication endpoint tests"""

    def test_register_creates_user(self, api_client):
        """POST /api/auth/register - should create new user"""
        unique_email = f"test_{uuid.uuid4().hex[:8]}@test.com"
        response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": unique_email, "password": os.getenv("TEST_PASSWORD", "Test1234!"), "role": "READER"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "Response should have access_token"
        assert "refresh_token" in data, "Response should have refresh_token"
        print(f"User registered: {unique_email}")

    def test_login_returns_access_token(self, api_client):
        """POST /api/auth/login - should return access_token"""
        response = api_client.post(
            f"{BASE_URL}/api/auth/login",
            data={"username": TEST_AUTHOR_EMAIL, "password": TEST_AUTHOR_PASSWORD},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "Response should have access_token"
        assert "refresh_token" in data, "Response should have refresh_token"
        print("Login successful, tokens received")

    def test_get_me_returns_user_data(self, api_client, author_token):
        """GET /api/auth/me - should return user data with Bearer token"""
        response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "email" in data, "Response should have email"
        assert "roles" in data, "Response should have roles"
        assert data["email"] == TEST_AUTHOR_EMAIL, f"Email should be {TEST_AUTHOR_EMAIL}"
        print(f"User data retrieved: {data['email']}, roles: {data['roles']}")


# ============== CATEGORIES ==============
class TestCategories:
    """Categories endpoint tests"""

    def test_get_categories_returns_8_categories_and_62_tags(self, api_client):
        """GET /api/categories - should return 8 categories and 62 tags"""
        response = api_client.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "categories" in data, "Response should have categories"
        assert "tags" in data, "Response should have tags"
        
        categories = data["categories"]
        tags = data["tags"]
        
        assert len(categories) == 8, f"Expected 8 categories, got {len(categories)}"
        assert len(tags) == 62, f"Expected 62 tags, got {len(tags)}"
        
        print(f"Categories: {list(categories.keys())}")
        print(f"Tags count: {len(tags)}")


# ============== WORKS ==============
class TestWorks:
    """Works endpoint tests"""

    def test_list_works(self, api_client):
        """GET /api/works - should return list of works"""
        response = api_client.get(f"{BASE_URL}/api/works")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        print(f"Found {len(data)} works")

    def test_create_work_requires_author_role(self, api_client, author_token):
        """POST /api/works - should create work with AUTHOR role"""
        work_data = {
            "titulo": f"TEST_Work_{uuid.uuid4().hex[:8]}",
            "categoria": "MUSICA",
            "descricao": "Test work description for iteration 4 testing"
        }
        response = api_client.post(
            f"{BASE_URL}/api/works",
            json=work_data,
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data, "Response should have work id"
        print(f"Work created with id: {data['id']}")

    def test_get_work_by_id(self, api_client):
        """GET /api/works/{id} - should return work details"""
        response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("id") == TEST_WORK_ID, "Work ID should match"
        print(f"Work retrieved: {data.get('titulo')}")


# ============== FEATURED PROJECTS ==============
class TestFeaturedProjects:
    """Featured projects endpoint tests"""

    def test_get_featured_returns_list(self, api_client):
        """GET /api/featured - should return featured projects list"""
        response = api_client.get(f"{BASE_URL}/api/featured")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        if len(data) > 0:
            featured = data[0]
            assert "featured_id" in featured, "Featured should have featured_id"
            assert "work" in featured, "Featured should have work object"
        print(f"Found {len(data)} featured projects")

    def test_feature_project_requires_admin(self, api_client, author_token):
        """POST /api/featured - should require admin role"""
        response = api_client.post(
            f"{BASE_URL}/api/featured",
            params={"work_id": TEST_WORK_ID, "reason": "Test", "order": 99},
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for non-admin, got {response.status_code}"
        print("Non-admin correctly rejected from featuring projects")

    def test_unfeature_requires_admin(self, api_client, reader_token):
        """DELETE /api/featured/{id} - should require admin role"""
        response = api_client.delete(
            f"{BASE_URL}/api/featured/fake-id",
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for non-admin, got {response.status_code}"
        print("Non-admin correctly rejected from unfeaturing projects")


# ============== COMMENTS ==============
class TestComments:
    """Comments endpoint tests"""

    def test_get_comments_public(self, api_client):
        """GET /api/works/{work_id}/comments - should return comments list (public)"""
        response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        print(f"Found {len(data)} comments on work")

    def test_create_comment_requires_auth(self, api_client):
        """POST /api/works/{work_id}/comments - should require authentication"""
        response = api_client.post(
            f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments",
            params={"content": "Test comment"}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Unauthenticated comment creation correctly rejected")

    def test_create_comment_authenticated(self, api_client, reader_token):
        """POST /api/works/{work_id}/comments - authenticated user can create comment"""
        test_content = f"Test comment {uuid.uuid4().hex[:8]}"
        response = api_client.post(
            f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments",
            params={"content": test_content},
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("ok") == True, "Response should have ok: true"
        assert "id" in data, "Response should have comment id"
        print(f"Comment created with id: {data['id']}")

    def test_like_comment_toggle(self, api_client, reader_token):
        """POST /api/comments/{id}/like - should toggle like"""
        # First get a comment id
        comments_response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        comments = comments_response.json()
        
        if len(comments) == 0:
            pytest.skip("No comments to test like functionality")
        
        comment_id = comments[0]["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/comments/{comment_id}/like",
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("ok") == True, "Response should have ok: true"
        assert "liked" in data, "Response should have liked field"
        print(f"Comment like toggled, liked: {data['liked']}")


# ============== AUTHOR REPORTS ==============
class TestAuthorReports:
    """Author reports endpoint tests"""

    def test_get_reports_requires_auth(self, api_client):
        """GET /api/author/reports - should require authentication"""
        response = api_client.get(f"{BASE_URL}/api/author/reports")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Unauthenticated reports request correctly rejected")

    def test_get_reports_requires_author_role(self, api_client, reader_token):
        """GET /api/author/reports - should require AUTHOR role"""
        response = api_client.get(
            f"{BASE_URL}/api/author/reports",
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for non-author, got {response.status_code}"
        print("Non-author correctly rejected from reports")

    def test_get_reports_as_author(self, api_client, author_token):
        """GET /api/author/reports - author can access reports"""
        response = api_client.get(
            f"{BASE_URL}/api/author/reports",
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "summary" in data, "Response should have summary"
        assert "campaigns" in data, "Response should have campaigns"
        
        summary = data["summary"]
        assert "total_works" in summary, "Summary should have total_works"
        assert "total_raised" in summary, "Summary should have total_raised"
        assert "followers" in summary, "Summary should have followers"
        print(f"Author reports: {summary['total_works']} works, raised: {summary['total_raised']}")


# ============== MATCHING SUGGESTIONS ==============
class TestMatchingSuggestions:
    """Matching suggestions endpoint tests"""

    def test_matching_requires_auth(self, api_client):
        """GET /api/matching/suggestions - should require authentication"""
        response = api_client.get(f"{BASE_URL}/api/matching/suggestions")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Unauthenticated matching request correctly rejected")

    def test_matching_suggestions_author(self, api_client, author_token):
        """GET /api/matching/suggestions - author gets partner suggestions"""
        response = api_client.get(
            f"{BASE_URL}/api/matching/suggestions",
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Response is a list directly (empty for authors without matching partners)
        assert isinstance(data, list), "Response should be a list"
        print(f"Author received {len(data)} matching suggestions")

    def test_matching_suggestions_sponsor(self, api_client, sponsor_token):
        """GET /api/matching/suggestions - sponsor gets campaign suggestions"""
        response = api_client.get(
            f"{BASE_URL}/api/matching/suggestions",
            headers={"Authorization": f"Bearer {sponsor_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Response is a list of work suggestions for sponsors
        assert isinstance(data, list), "Response should be a list"
        if len(data) > 0:
            suggestion = data[0]
            assert "work" in suggestion, "Suggestion should have work"
            assert "match_score" in suggestion, "Suggestion should have match_score"
        print(f"Sponsor received {len(data)} matching suggestions")


# ============== NOTIFICATIONS ==============
class TestNotifications:
    """Notifications endpoint tests"""

    def test_notifications_requires_auth(self, api_client):
        """GET /api/notifications - should require authentication"""
        response = api_client.get(f"{BASE_URL}/api/notifications")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Unauthenticated notifications request correctly rejected")

    def test_get_notifications_authenticated(self, api_client, author_token):
        """GET /api/notifications - authenticated user can get notifications"""
        response = api_client.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        print(f"User has {len(data)} notifications")


# ============== PWA MANIFEST ==============
class TestPWAManifest:
    """PWA manifest tests"""

    def test_manifest_accessible(self, api_client):
        """GET /manifest.json - should return PWA manifest"""
        response = api_client.get(f"{BASE_URL}/manifest.json")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("name") == "Mecenas - Crowdfunding Cultural", f"Name should be 'Mecenas - Crowdfunding Cultural', got {data.get('name')}"
        assert data.get("short_name") == "Mecenas", f"Short name should be 'Mecenas', got {data.get('short_name')}"
        print(f"PWA manifest valid: {data.get('name')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
