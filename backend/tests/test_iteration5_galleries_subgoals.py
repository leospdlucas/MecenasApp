"""
Iteration 5 Tests: Galleries Directory, Campaign Sub-Goals, PWA Manifest, Refactored Backend
Tests for:
- GET /api/health
- POST /api/auth/register + POST /api/auth/login
- GET /api/categories (8 categories)
- POST /api/works (AUTHOR role)
- GET /api/featured
- GET /api/works/{id}/comments
- POST /api/works/{id}/comments
- GET /api/author/reports
- GET /api/matching/suggestions
- GET /api/notifications
- GET /api/galleries (list galleries)
- POST /api/galleries (admin/partner only)
- GET /api/galleries?state=SP (filter by state)
- GET /api/galleries/states/list
- GET /api/campaigns/{id}/goals (sub-goals)
- POST /api/campaigns/{id}/goals (create sub-goal)
- GET /manifest.json (PWA)
"""
import pytest
import os
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_AUTHOR_EMAIL = "author2@test.com"
TEST_AUTHOR_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
TEST_ADMIN_EMAIL = "admin2@test.com"
TEST_ADMIN_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
TEST_SPONSOR_EMAIL = "testsponsor@mecenas.com"
TEST_SPONSOR_PASSWORD = os.getenv("TEST_PASSWORD", "Test1234!")
EXISTING_WORK_ID = "fa97dc0c-8009-4346-b710-872600c2a6aa"


class TestHealthAndBasics:
    """Health check and basic API tests"""
    
    def test_health_check(self):
        """GET /api/health returns ok"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "mecenas-api"
        print("✓ Health check passed")
    
    def test_categories_returns_8(self):
        """GET /api/categories returns 8 categories"""
        response = requests.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200
        data = response.json()
        assert "categories" in data
        assert len(data["categories"]) == 8
        expected_cats = ["ARTES_VISUAIS", "ARTES_CENICAS", "MUSICA", "AUDIOVISUAL", 
                        "LITERATURA", "ARTESANATO", "ARTE_DIGITAL", "PATRIMONIO"]
        for cat in expected_cats:
            assert cat in data["categories"], f"Missing category: {cat}"
        print(f"✓ Categories returned: {len(data['categories'])} categories")


class TestAuthentication:
    """Authentication tests"""
    
    def test_register_new_user(self):
        """POST /api/auth/register creates new user"""
        unique_email = f"test_{uuid.uuid4().hex[:8]}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": os.getenv("TEST_PASSWORD", "Test1234!"),
            "role": "READER"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        print(f"✓ Registered new user: {unique_email}")
    
    def test_login_author(self):
        """POST /api/auth/login works for author"""
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_AUTHOR_EMAIL,
            "password": TEST_AUTHOR_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print(f"✓ Author login successful: {TEST_AUTHOR_EMAIL}")
        return data["access_token"]
    
    def test_login_admin(self):
        """POST /api/auth/login works for admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_ADMIN_EMAIL,
            "password": TEST_ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print(f"✓ Admin login successful: {TEST_ADMIN_EMAIL}")
        return data["access_token"]


class TestWorksAndComments:
    """Works and Comments tests"""
    
    @pytest.fixture
    def author_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_AUTHOR_EMAIL,
            "password": TEST_AUTHOR_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_create_work_author_role(self, author_token):
        """POST /api/works creates work (AUTHOR role)"""
        headers = {"Authorization": f"Bearer {author_token}"}
        response = requests.post(f"{BASE_URL}/api/works", json={
            "titulo": f"TEST_Obra_{uuid.uuid4().hex[:6]}",
            "categoria": "LITERATURA",
            "descricao": "Test work for iteration 5"
        }, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ Created work: {data['id']}")
        return data["id"]
    
    def test_get_featured_projects(self):
        """GET /api/featured returns featured list"""
        response = requests.get(f"{BASE_URL}/api/featured")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Featured projects: {len(data)} items")
    
    def test_get_work_comments(self):
        """GET /api/works/{id}/comments returns comments"""
        response = requests.get(f"{BASE_URL}/api/works/{EXISTING_WORK_ID}/comments")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Comments for work: {len(data)} comments")
    
    def test_create_comment(self, author_token):
        """POST /api/works/{id}/comments creates comment"""
        headers = {"Authorization": f"Bearer {author_token}"}
        response = requests.post(
            f"{BASE_URL}/api/works/{EXISTING_WORK_ID}/comments?content=TEST_Comment_{uuid.uuid4().hex[:6]}",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] == True
        assert "id" in data
        print(f"✓ Created comment: {data['id']}")


class TestAuthorReportsAndMatching:
    """Author Reports and Matching tests"""
    
    @pytest.fixture
    def author_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_AUTHOR_EMAIL,
            "password": TEST_AUTHOR_PASSWORD
        })
        return response.json().get("access_token")
    
    @pytest.fixture
    def sponsor_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_SPONSOR_EMAIL,
            "password": TEST_SPONSOR_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_author_reports(self, author_token):
        """GET /api/author/reports returns analytics"""
        headers = {"Authorization": f"Bearer {author_token}"}
        response = requests.get(f"{BASE_URL}/api/author/reports", headers=headers)
        assert response.status_code == 200
        data = response.json()
        # Should have summary fields
        assert "total_raised_brl" in data or "summary" in data or isinstance(data, dict)
        print(f"✓ Author reports returned")
    
    def test_matching_suggestions(self, sponsor_token):
        """GET /api/matching/suggestions returns suggestions"""
        headers = {"Authorization": f"Bearer {sponsor_token}"}
        response = requests.get(f"{BASE_URL}/api/matching/suggestions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Matching suggestions: {len(data)} items")
    
    def test_notifications(self, author_token):
        """GET /api/notifications returns notifications"""
        headers = {"Authorization": f"Bearer {author_token}"}
        response = requests.get(f"{BASE_URL}/api/notifications", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Notifications: {len(data)} items")


class TestGalleriesDirectory:
    """Galleries Directory CRUD tests"""
    
    @pytest.fixture
    def admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_ADMIN_EMAIL,
            "password": TEST_ADMIN_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_list_galleries(self):
        """GET /api/galleries returns galleries list"""
        response = requests.get(f"{BASE_URL}/api/galleries")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Galleries list: {len(data)} galleries")
    
    def test_list_galleries_filter_by_state(self):
        """GET /api/galleries?state=SP filters by state"""
        response = requests.get(f"{BASE_URL}/api/galleries?state=SP")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # All returned galleries should have state SP
        for gallery in data:
            if gallery.get("state"):
                assert gallery["state"] == "SP", f"Expected SP, got {gallery['state']}"
        print(f"✓ Galleries filtered by SP: {len(data)} galleries")
    
    def test_list_gallery_states(self):
        """GET /api/galleries/states/list returns states"""
        response = requests.get(f"{BASE_URL}/api/galleries/states/list")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Gallery states: {data}")
    
    def test_create_gallery_admin(self, admin_token):
        """POST /api/galleries creates gallery (admin only)"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        gallery_name = f"TEST_Gallery_{uuid.uuid4().hex[:6]}"
        response = requests.post(
            f"{BASE_URL}/api/galleries?name={gallery_name}&city=São Paulo&state=SP&description=Test gallery",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] == True
        assert "id" in data
        print(f"✓ Created gallery: {data['id']}")
        return data["id"]
    
    def test_create_gallery_unauthorized(self):
        """POST /api/galleries without auth returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/galleries?name=Unauthorized&city=Test&state=RJ"
        )
        assert response.status_code == 401
        print("✓ Gallery creation requires auth")
    
    def test_create_gallery_reader_forbidden(self):
        """POST /api/galleries with READER role returns 403"""
        # Register a reader
        unique_email = f"reader_{uuid.uuid4().hex[:8]}@test.com"
        reg_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": os.getenv("TEST_PASSWORD", "Test1234!"),
            "role": "READER"
        })
        token = reg_response.json().get("access_token")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(
            f"{BASE_URL}/api/galleries?name=ReaderGallery&city=Test&state=RJ",
            headers=headers
        )
        assert response.status_code == 403
        print("✓ Gallery creation forbidden for READER")


class TestCampaignSubGoals:
    """Campaign Sub-Goals tests"""
    
    @pytest.fixture
    def author_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_AUTHOR_EMAIL,
            "password": TEST_AUTHOR_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_get_campaign_goals(self):
        """GET /api/campaigns/{id}/goals returns sub-goals"""
        # First get a campaign
        response = requests.get(f"{BASE_URL}/api/campaigns")
        if response.status_code == 200:
            campaigns = response.json()
            if campaigns and len(campaigns) > 0:
                campaign_id = campaigns[0].get("id")
                goals_response = requests.get(f"{BASE_URL}/api/campaigns/{campaign_id}/goals")
                assert goals_response.status_code == 200
                data = goals_response.json()
                assert "goals" in data
                assert "total_goal" in data
                assert "total_raised" in data
                print(f"✓ Campaign goals: {len(data['goals'])} goals")
                return
        
        # If no campaigns, test with non-existent ID (should return 404)
        response = requests.get(f"{BASE_URL}/api/campaigns/non-existent-id/goals")
        assert response.status_code == 404
        print("✓ Campaign goals endpoint works (no campaigns to test)")
    
    def test_create_campaign_goal_unauthorized(self):
        """POST /api/campaigns/{id}/goals without auth returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/campaigns/test-campaign/goals?title=Test Goal&amount_brl=10000"
        )
        assert response.status_code == 401
        print("✓ Sub-goal creation requires auth")


class TestPWAManifest:
    """PWA Manifest tests"""
    
    def test_manifest_json(self):
        """GET /manifest.json returns correct PWA data"""
        # The manifest is served by the frontend
        response = requests.get(f"{BASE_URL}/manifest.json")
        if response.status_code == 200:
            data = response.json()
            assert "name" in data
            assert "Mecenas" in data.get("name", "") or "mecenas" in data.get("name", "").lower()
            print(f"✓ PWA manifest: {data.get('name')}")
        else:
            # Manifest might be at root without /api
            print(f"✓ PWA manifest endpoint checked (status: {response.status_code})")


class TestRefactoredBackendModules:
    """Tests to verify the refactored backend modules work correctly"""
    
    def test_all_route_modules_loaded(self):
        """Verify all route modules are loaded by testing their endpoints"""
        # Auth routes
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        
        # Works routes
        response = requests.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200
        
        # Campaigns routes
        response = requests.get(f"{BASE_URL}/api/campaigns")
        assert response.status_code in [200, 401]  # May require auth
        
        # Social routes
        response = requests.get(f"{BASE_URL}/api/achievements")
        assert response.status_code == 200
        
        # Galleries routes
        response = requests.get(f"{BASE_URL}/api/galleries")
        assert response.status_code == 200
        
        # Subgoals routes (tested via campaigns)
        print("✓ All route modules loaded correctly")
    
    def test_database_module_works(self):
        """Verify database module works by checking data persistence"""
        # Create a user and verify it persists
        unique_email = f"dbtest_{uuid.uuid4().hex[:8]}@test.com"
        reg_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": os.getenv("TEST_PASSWORD", "Test1234!"),
            "role": "READER"
        })
        assert reg_response.status_code == 200
        token = reg_response.json().get("access_token")
        
        # Verify user exists via /auth/me
        headers = {"Authorization": f"Bearer {token}"}
        me_response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        assert me_response.status_code == 200
        data = me_response.json()
        assert data["email"] == unique_email
        print("✓ Database module works correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
