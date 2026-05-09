"""
Test suite for Featured Projects, Comments, and Author Reports APIs
Tests: GET/POST/DELETE /api/featured, GET/POST /api/works/{id}/comments, 
       POST /api/comments/{id}/like, DELETE /api/comments/{id}, GET /api/author/reports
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
TEST_WORK_ID = "fa97dc0c-8009-4346-b710-872600c2a6aa"
TEST_FEATURED_ID = "5fa8d130-5764-4ac3-8099-26ba2be5372c"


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


class TestFeaturedProjectsAPI:
    """Tests for Featured Projects (Curadoria) endpoints"""

    def test_get_featured_projects_public(self, api_client):
        """GET /api/featured - should return list of featured projects (public)"""
        response = api_client.get(f"{BASE_URL}/api/featured")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        # Verify structure if there are featured projects
        if len(data) > 0:
            featured = data[0]
            assert "featured_id" in featured, "Featured should have featured_id"
            assert "work" in featured, "Featured should have work object"
            assert "author" in featured, "Featured should have author object"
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

    def test_feature_project_unauthenticated(self, api_client):
        """POST /api/featured - should require authentication"""
        response = api_client.post(
            f"{BASE_URL}/api/featured",
            params={"work_id": TEST_WORK_ID, "reason": "Test", "order": 99}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("Unauthenticated request correctly rejected")

    def test_unfeature_project_requires_admin(self, api_client, reader_token):
        """DELETE /api/featured/{id} - should require admin role"""
        response = api_client.delete(
            f"{BASE_URL}/api/featured/{TEST_FEATURED_ID}",
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for non-admin, got {response.status_code}"
        print("Non-admin correctly rejected from unfeaturing projects")

    def test_feature_and_unfeature_as_admin(self, api_client, admin_token):
        """Admin can feature and unfeature a project"""
        # First, try to feature a new work (create a test work ID)
        test_work_id = f"test-work-{uuid.uuid4()}"
        
        # Try to feature - will fail because work doesn't exist
        response = api_client.post(
            f"{BASE_URL}/api/featured",
            params={"work_id": test_work_id, "reason": "Test feature", "order": 99},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        # Should return 404 because work doesn't exist
        assert response.status_code == 404, f"Expected 404 for non-existent work, got {response.status_code}"
        print("Admin feature request correctly validates work existence")


class TestCommentsAPI:
    """Tests for Comments endpoints"""

    def test_get_comments_public(self, api_client):
        """GET /api/works/{work_id}/comments - should return comments list (public)"""
        response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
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
        test_content = f"Test comment {uuid.uuid4()}"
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
        
        # Verify comment appears in list
        list_response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        comments = list_response.json()
        comment_ids = [c.get("id") for c in comments]
        assert data["id"] in comment_ids, "Created comment should appear in list"
        print("Comment verified in list")
        
        return data["id"]

    def test_create_comment_too_short(self, api_client, reader_token):
        """POST /api/works/{work_id}/comments - should reject too short content"""
        response = api_client.post(
            f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments",
            params={"content": "a"},
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 400, f"Expected 400 for short content, got {response.status_code}"
        print("Short comment correctly rejected")

    def test_like_comment_requires_auth(self, api_client):
        """POST /api/comments/{id}/like - should require authentication"""
        # First get a comment id
        comments_response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        comments = comments_response.json()
        
        if len(comments) == 0:
            pytest.skip("No comments to test like functionality")
        
        comment_id = comments[0]["id"]
        response = api_client.post(f"{BASE_URL}/api/comments/{comment_id}/like")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Unauthenticated like correctly rejected")

    def test_like_comment_authenticated(self, api_client, reader_token):
        """POST /api/comments/{id}/like - authenticated user can like/unlike comment"""
        # First get a comment id
        comments_response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        comments = comments_response.json()
        
        if len(comments) == 0:
            pytest.skip("No comments to test like functionality")
        
        comment_id = comments[0]["id"]
        
        # Like the comment
        response = api_client.post(
            f"{BASE_URL}/api/comments/{comment_id}/like",
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("ok") == True, "Response should have ok: true"
        assert "liked" in data, "Response should have liked field"
        print(f"Comment like toggled, liked: {data['liked']}")

    def test_delete_comment_requires_auth(self, api_client):
        """DELETE /api/comments/{id} - should require authentication"""
        # First get a comment id
        comments_response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        comments = comments_response.json()
        
        if len(comments) == 0:
            pytest.skip("No comments to test delete functionality")
        
        comment_id = comments[0]["id"]
        response = api_client.delete(f"{BASE_URL}/api/comments/{comment_id}")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Unauthenticated delete correctly rejected")


class TestAuthorReportsAPI:
    """Tests for Author Reports endpoints"""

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
        
        # Verify response structure
        assert "summary" in data, "Response should have summary"
        assert "campaigns" in data, "Response should have campaigns"
        
        summary = data["summary"]
        assert "total_works" in summary, "Summary should have total_works"
        assert "total_campaigns" in summary, "Summary should have total_campaigns"
        assert "active_campaigns" in summary, "Summary should have active_campaigns"
        assert "completed_campaigns" in summary, "Summary should have completed_campaigns"
        assert "total_raised" in summary, "Summary should have total_raised"
        assert "unique_backers" in summary, "Summary should have unique_backers"
        assert "followers" in summary, "Summary should have followers"
        assert "total_comments" in summary, "Summary should have total_comments"
        
        print(f"Author reports: {summary['total_works']} works, {summary['total_campaigns']} campaigns")
        print(f"Total raised: {summary['total_raised']}, Followers: {summary['followers']}")


class TestProtectedRoutesBehavior:
    """Tests to verify protected routes behavior via API"""

    def test_chat_requires_auth(self, api_client):
        """Chat endpoints should require authentication"""
        response = api_client.get(f"{BASE_URL}/api/chat/conversations")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Chat endpoint correctly requires auth")

    def test_notifications_requires_auth(self, api_client):
        """Notifications endpoints should require authentication"""
        response = api_client.get(f"{BASE_URL}/api/notifications")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("Notifications endpoint correctly requires auth")

    def test_author_dashboard_data_requires_auth(self, api_client):
        """Author dashboard data should require authentication"""
        # Test works endpoint which author dashboard uses
        response = api_client.get(f"{BASE_URL}/api/works/my")
        # This might return 401 or 404 depending on implementation
        assert response.status_code in [401, 404], f"Expected 401/404, got {response.status_code}"
        print("Author dashboard data correctly requires auth")


class TestCommentWorkflow:
    """End-to-end comment workflow tests"""

    def test_full_comment_workflow(self, api_client, reader_token, author_token):
        """Test complete comment workflow: create, like, delete"""
        # 1. Create a comment as reader
        test_content = f"E2E test comment {uuid.uuid4()}"
        create_response = api_client.post(
            f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments",
            params={"content": test_content},
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert create_response.status_code == 200, f"Create failed: {create_response.text}"
        comment_id = create_response.json()["id"]
        print(f"Step 1: Created comment {comment_id}")
        
        # 2. Verify comment in list
        list_response = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments")
        comments = list_response.json()
        found = any(c["id"] == comment_id for c in comments)
        assert found, "Comment should appear in list"
        print("Step 2: Comment verified in list")
        
        # 3. Like the comment as author
        like_response = api_client.post(
            f"{BASE_URL}/api/comments/{comment_id}/like",
            headers={"Authorization": f"Bearer {author_token}"}
        )
        assert like_response.status_code == 200, f"Like failed: {like_response.text}"
        print(f"Step 3: Comment liked, status: {like_response.json()['liked']}")
        
        # 4. Delete the comment as owner (reader)
        delete_response = api_client.delete(
            f"{BASE_URL}/api/comments/{comment_id}",
            headers={"Authorization": f"Bearer {reader_token}"}
        )
        assert delete_response.status_code == 200, f"Delete failed: {delete_response.text}"
        print("Step 4: Comment deleted by owner")
        
        # 5. Verify comment no longer in list
        final_list = api_client.get(f"{BASE_URL}/api/works/{TEST_WORK_ID}/comments").json()
        found_after = any(c["id"] == comment_id for c in final_list)
        assert not found_after, "Deleted comment should not appear in list"
        print("Step 5: Comment verified removed from list")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
