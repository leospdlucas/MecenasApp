"""
Backend tests for Search and Follow functionality
Tests: /api/search/works, /api/search/authors, /api/users/{author_id}/follow endpoints
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndBasics:
    """Basic health check tests"""
    
    def test_health_endpoint(self):
        """Test health endpoint is working"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") in ["healthy", "ok"]
        print(f"SUCCESS: Health check passed - {data}")

    def test_categories_endpoint(self):
        """Test categories endpoint returns data"""
        response = requests.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200
        data = response.json()
        assert "categories" in data
        print(f"SUCCESS: Categories returned - {list(data['categories'].keys())}")


class TestSearchWorks:
    """Tests for /api/search/works endpoint"""
    
    def test_search_works_no_filters(self):
        """Test search works without any filters"""
        response = requests.get(f"{BASE_URL}/api/search/works")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        assert "total" in data
        assert isinstance(data["works"], list)
        print(f"SUCCESS: Search works returned {data['total']} results")
    
    def test_search_works_with_query(self):
        """Test search works with text query"""
        response = requests.get(f"{BASE_URL}/api/search/works?q=teste")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        print(f"SUCCESS: Search with query 'teste' returned {data['total']} results")
    
    def test_search_works_by_category_visual(self):
        """Test search works filtered by VISUAL category"""
        response = requests.get(f"{BASE_URL}/api/search/works?categoria=VISUAL")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        # Verify all returned works have VISUAL category
        for work in data["works"]:
            assert work.get("categoria") == "VISUAL", f"Work {work.get('titulo')} has wrong category"
        print(f"SUCCESS: Search by VISUAL category returned {data['total']} results")
    
    def test_search_works_by_category_performance(self):
        """Test search works filtered by PERFORMANCE category"""
        response = requests.get(f"{BASE_URL}/api/search/works?categoria=PERFORMANCE")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        for work in data["works"]:
            assert work.get("categoria") == "PERFORMANCE"
        print(f"SUCCESS: Search by PERFORMANCE category returned {data['total']} results")
    
    def test_search_works_by_category_narrativa(self):
        """Test search works filtered by NARRATIVA category"""
        response = requests.get(f"{BASE_URL}/api/search/works?categoria=NARRATIVA")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        for work in data["works"]:
            assert work.get("categoria") == "NARRATIVA"
        print(f"SUCCESS: Search by NARRATIVA category returned {data['total']} results")
    
    def test_search_works_by_category_audiovisual(self):
        """Test search works filtered by AUDIOVISUAL category"""
        response = requests.get(f"{BASE_URL}/api/search/works?categoria=AUDIOVISUAL")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        for work in data["works"]:
            assert work.get("categoria") == "AUDIOVISUAL"
        print(f"SUCCESS: Search by AUDIOVISUAL category returned {data['total']} results")
    
    def test_search_works_with_campaign_filter(self):
        """Test search works with has_campaign filter"""
        response = requests.get(f"{BASE_URL}/api/search/works?has_campaign=true")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        # Verify all returned works have a campaign
        for work in data["works"]:
            assert work.get("campaign") is not None, f"Work {work.get('titulo')} has no campaign"
        print(f"SUCCESS: Search with campaign filter returned {data['total']} results")
    
    def test_search_works_sort_recent(self):
        """Test search works sorted by recent"""
        response = requests.get(f"{BASE_URL}/api/search/works?sort=recent")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        print(f"SUCCESS: Search sorted by recent returned {data['total']} results")
    
    def test_search_works_sort_popular(self):
        """Test search works sorted by popular"""
        response = requests.get(f"{BASE_URL}/api/search/works?sort=popular")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        print(f"SUCCESS: Search sorted by popular returned {data['total']} results")
    
    def test_search_works_pagination(self):
        """Test search works pagination"""
        response = requests.get(f"{BASE_URL}/api/search/works?skip=0&limit=5")
        assert response.status_code == 200
        data = response.json()
        assert "works" in data
        assert data["skip"] == 0
        assert data["limit"] == 5
        assert len(data["works"]) <= 5
        print(f"SUCCESS: Pagination working - returned {len(data['works'])} of {data['total']} results")


class TestSearchAuthors:
    """Tests for /api/search/authors endpoint"""
    
    def test_search_authors_no_filters(self):
        """Test search authors without any filters"""
        response = requests.get(f"{BASE_URL}/api/search/authors")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        assert "total" in data
        assert isinstance(data["authors"], list)
        print(f"SUCCESS: Search authors returned {data['total']} results")
    
    def test_search_authors_with_query(self):
        """Test search authors with text query"""
        response = requests.get(f"{BASE_URL}/api/search/authors?q=test")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        print(f"SUCCESS: Search authors with query 'test' returned {data['total']} results")
    
    def test_search_authors_sort_popular(self):
        """Test search authors sorted by popular"""
        response = requests.get(f"{BASE_URL}/api/search/authors?sort=popular")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        print(f"SUCCESS: Search authors sorted by popular returned {data['total']} results")
    
    def test_search_authors_sort_recent(self):
        """Test search authors sorted by recent"""
        response = requests.get(f"{BASE_URL}/api/search/authors?sort=recent")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        print(f"SUCCESS: Search authors sorted by recent returned {data['total']} results")
    
    def test_search_authors_pagination(self):
        """Test search authors pagination"""
        response = requests.get(f"{BASE_URL}/api/search/authors?skip=0&limit=5")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        assert data["skip"] == 0
        assert data["limit"] == 5
        assert len(data["authors"]) <= 5
        print(f"SUCCESS: Authors pagination working - returned {len(data['authors'])} of {data['total']} results")
    
    def test_search_authors_response_structure(self):
        """Test search authors response has correct structure"""
        response = requests.get(f"{BASE_URL}/api/search/authors?limit=1")
        assert response.status_code == 200
        data = response.json()
        if data["authors"]:
            author = data["authors"][0]
            # Check expected fields
            assert "id" in author
            assert "followers_count" in author
            assert "works_count" in author
            assert "total_raised_brl" in author
            print(f"SUCCESS: Author response structure is correct - {author.get('name', author.get('email'))}")
        else:
            print("INFO: No authors found to verify structure")


class TestFollowStatus:
    """Tests for /api/users/{author_id}/follow/status endpoint"""
    
    def test_follow_status_unauthenticated(self):
        """Test follow status returns false when not authenticated"""
        # Use a random author_id
        response = requests.get(f"{BASE_URL}/api/users/some-author-id/follow/status")
        assert response.status_code == 200
        data = response.json()
        assert "following" in data
        assert data["following"] == False
        print(f"SUCCESS: Follow status returns false for unauthenticated user")
    
    def test_follow_status_with_real_author(self):
        """Test follow status with a real author from search"""
        # First get an author
        authors_response = requests.get(f"{BASE_URL}/api/search/authors?limit=1")
        if authors_response.status_code == 200 and authors_response.json().get("authors"):
            author_id = authors_response.json()["authors"][0]["id"]
            response = requests.get(f"{BASE_URL}/api/users/{author_id}/follow/status")
            assert response.status_code == 200
            data = response.json()
            assert "following" in data
            print(f"SUCCESS: Follow status for author {author_id}: {data['following']}")
        else:
            print("INFO: No authors found to test follow status")


class TestFollowUnfollow:
    """Tests for POST/DELETE /api/users/{author_id}/follow endpoints"""
    
    def test_follow_author_unauthenticated(self):
        """Test follow author returns 401 when not authenticated"""
        response = requests.post(f"{BASE_URL}/api/users/some-author-id/follow")
        assert response.status_code == 401
        print(f"SUCCESS: Follow returns 401 for unauthenticated user")
    
    def test_unfollow_author_unauthenticated(self):
        """Test unfollow author returns 401 when not authenticated"""
        response = requests.delete(f"{BASE_URL}/api/users/some-author-id/follow")
        assert response.status_code == 401
        print(f"SUCCESS: Unfollow returns 401 for unauthenticated user")


class TestAuthenticatedFollow:
    """Tests for follow/unfollow with authentication"""
    
    @pytest.fixture
    def auth_session(self):
        """Create authenticated session via dev login"""
        session = requests.Session()
        # Register a test user
        test_email = f"test_follow_{uuid.uuid4().hex[:8]}@test.com"
        test_password = os.getenv("TEST_PASSWORD", "testpass123")
        
        # Try to register
        register_response = session.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": test_password,
            "role": "READER"
        })
        
        if register_response.status_code in [200, 201]:
            data = register_response.json()
            token = data.get("token")
            if token:
                session.headers.update({"Authorization": f"Bearer {token}"})
                return session, data.get("user", {}).get("id")
        
        # If registration fails, try login
        login_response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_email,
            "password": test_password
        })
        
        if login_response.status_code == 200:
            data = login_response.json()
            token = data.get("token")
            if token:
                session.headers.update({"Authorization": f"Bearer {token}"})
                return session, data.get("user", {}).get("id")
        
        pytest.skip("Could not authenticate - skipping authenticated tests")
    
    def test_follow_and_unfollow_flow(self, auth_session):
        """Test complete follow and unfollow flow"""
        session, user_id = auth_session
        
        # Get an author to follow
        authors_response = session.get(f"{BASE_URL}/api/search/authors?limit=1")
        if authors_response.status_code != 200 or not authors_response.json().get("authors"):
            pytest.skip("No authors found to test follow flow")
        
        author = authors_response.json()["authors"][0]
        author_id = author["id"]
        
        # Skip if trying to follow self
        if author_id == user_id:
            pytest.skip("Cannot follow self - need different author")
        
        # Follow the author
        follow_response = session.post(f"{BASE_URL}/api/users/{author_id}/follow")
        assert follow_response.status_code in [200, 400]  # 400 if already following
        
        if follow_response.status_code == 200:
            data = follow_response.json()
            assert data.get("ok") == True
            print(f"SUCCESS: Followed author {author_id}")
        
        # Check follow status
        status_response = session.get(f"{BASE_URL}/api/users/{author_id}/follow/status")
        assert status_response.status_code == 200
        assert status_response.json().get("following") == True
        print(f"SUCCESS: Follow status confirmed as True")
        
        # Unfollow the author
        unfollow_response = session.delete(f"{BASE_URL}/api/users/{author_id}/follow")
        assert unfollow_response.status_code == 200
        data = unfollow_response.json()
        assert data.get("ok") == True
        print(f"SUCCESS: Unfollowed author {author_id}")
        
        # Verify unfollow
        status_response = session.get(f"{BASE_URL}/api/users/{author_id}/follow/status")
        assert status_response.status_code == 200
        assert status_response.json().get("following") == False
        print(f"SUCCESS: Follow status confirmed as False after unfollow")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
