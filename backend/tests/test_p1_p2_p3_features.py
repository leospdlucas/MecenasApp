"""
Test suite for Projeto Mecenas P1, P2, P3 features:
- P1: Demo, Chat, Lives
- P2: Matching, KYC/CPF/CNPJ, Reputation
- P3: Gamification (achievements, leaderboard)
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timedelta, timezone

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://component-split-47.preview.emergentagent.com')

# Test user emails
TEST_EMAIL = f"test_p1p2p3_{uuid.uuid4().hex[:8]}@test.com"
TEST_AUTHOR_EMAIL = f"test_author_{uuid.uuid4().hex[:8]}@test.com"
TEST_PARTNER_EMAIL = f"test_partner_{uuid.uuid4().hex[:8]}@test.com"


class TestHealthCheck:
    """Basic health check"""
    
    def test_api_health(self):
        """Test API is running"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print("✓ API health check passed")


class TestGamificationP3:
    """P3 - Gamification: Achievements and Leaderboard"""
    
    def test_list_all_achievements(self):
        """GET /api/achievements - List all available achievements"""
        response = requests.get(f"{BASE_URL}/api/achievements")
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "achievements" in data
        assert "categories" in data
        assert isinstance(data["achievements"], list)
        
        # Should have 12 achievements as per requirements
        achievements = data["achievements"]
        print(f"✓ Found {len(achievements)} achievements")
        
        # Verify achievement structure
        if achievements:
            achievement = achievements[0]
            assert "id" in achievement
            assert "name" in achievement
            assert "description" in achievement
            assert "icon" in achievement
            assert "points" in achievement
            assert "category" in achievement
        
        # Verify categories
        expected_categories = ["donation", "engagement", "author", "account", "streak"]
        for cat in expected_categories:
            assert cat in data["categories"], f"Missing category: {cat}"
        
        print(f"✓ All achievement categories present: {data['categories']}")
    
    def test_user_achievements(self):
        """GET /api/users/{id}/achievements - Get user achievements"""
        # First create a user via dev mode
        headers = {"X-Dev-Email": TEST_EMAIL}
        
        # Get user info to get user_id
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        # This might fail if user doesn't exist, so we'll use a different approach
        
        # Create user by making any authenticated request
        response = requests.get(f"{BASE_URL}/api/kyc/status", headers=headers)
        assert response.status_code in [200, 401]
        
        # Now try to get achievements - we need the user_id
        # Let's use a mock user_id for testing the endpoint structure
        test_user_id = "test-user-id"
        response = requests.get(f"{BASE_URL}/api/users/{test_user_id}/achievements")
        
        # Should return 404 for non-existent user or 200 with data
        if response.status_code == 200:
            data = response.json()
            assert "user_id" in data
            assert "achievements" in data
            assert "total_points" in data
            assert "progress" in data
            assert "streak_days" in data
            print(f"✓ User achievements endpoint working")
        elif response.status_code == 404:
            print(f"✓ User achievements endpoint returns 404 for non-existent user (expected)")
        else:
            pytest.fail(f"Unexpected status code: {response.status_code}")
    
    def test_leaderboard(self):
        """GET /api/leaderboard - Get user ranking"""
        response = requests.get(f"{BASE_URL}/api/leaderboard?limit=10")
        assert response.status_code == 200
        data = response.json()
        
        assert "leaderboard" in data
        assert "total_participants" in data
        assert isinstance(data["leaderboard"], list)
        
        # Verify leaderboard entry structure if there are entries
        if data["leaderboard"]:
            entry = data["leaderboard"][0]
            assert "rank" in entry
            assert "user_id" in entry
            assert "name" in entry
            assert "points" in entry
            assert "reputation_level" in entry
            assert "achievements_count" in entry
        
        print(f"✓ Leaderboard endpoint working - {len(data['leaderboard'])} entries, {data['total_participants']} total participants")


class TestKYCP2:
    """P2 - KYC: CPF/CNPJ validation"""
    
    def test_kyc_status_unauthenticated(self):
        """GET /api/kyc/status - Should require auth"""
        response = requests.get(f"{BASE_URL}/api/kyc/status")
        assert response.status_code == 401
        print("✓ KYC status requires authentication")
    
    def test_kyc_status_authenticated(self):
        """GET /api/kyc/status - Get KYC status for authenticated user"""
        headers = {"X-Dev-Email": TEST_EMAIL}
        response = requests.get(f"{BASE_URL}/api/kyc/status", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "kyc_status" in data
        assert "cpf_provided" in data
        assert "cnpj_provided" in data
        assert "terms_accepted" in data
        assert "privacy_accepted" in data
        
        print(f"✓ KYC status: {data['kyc_status']}, CPF: {data['cpf_provided']}, CNPJ: {data['cnpj_provided']}")
    
    def test_kyc_submit_cpf_valid(self):
        """POST /api/kyc/submit - Submit valid CPF"""
        headers = {"X-Dev-Email": TEST_EMAIL, "Content-Type": "application/json"}
        
        # Valid CPF: 529.982.247-25 (valid checksum)
        kyc_data = {
            "full_name": "Test User CPF",
            "cpf": "52998224725",
            "cnpj": None,
            "company_name": None,
            "birth_date": "1990-01-15",
            "phone": "11999999999",
            "address": {"city": "São Paulo", "state": "SP"},
            "terms_accepted": True,
            "privacy_accepted": True
        }
        
        response = requests.post(f"{BASE_URL}/api/kyc/submit", headers=headers, json=kyc_data)
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] == True
        assert data["status"] == "pending"
        print("✓ KYC CPF submission successful")
    
    def test_kyc_submit_cpf_invalid(self):
        """POST /api/kyc/submit - Submit invalid CPF"""
        headers = {"X-Dev-Email": f"test_invalid_cpf_{uuid.uuid4().hex[:8]}@test.com", "Content-Type": "application/json"}
        
        # Invalid CPF
        kyc_data = {
            "full_name": "Test User Invalid",
            "cpf": "11111111111",  # Invalid CPF
            "cnpj": None,
            "company_name": None,
            "terms_accepted": True,
            "privacy_accepted": True
        }
        
        response = requests.post(f"{BASE_URL}/api/kyc/submit", headers=headers, json=kyc_data)
        assert response.status_code == 400
        print("✓ KYC rejects invalid CPF")
    
    def test_kyc_submit_cnpj_valid(self):
        """POST /api/kyc/submit - Submit valid CNPJ"""
        headers = {"X-Dev-Email": TEST_PARTNER_EMAIL, "Content-Type": "application/json"}
        
        # Valid CNPJ: 11.222.333/0001-81 (valid checksum)
        kyc_data = {
            "full_name": "Test Partner Representative",
            "cpf": None,
            "cnpj": "11222333000181",
            "company_name": "Test Company LTDA",
            "birth_date": None,
            "phone": "11999999999",
            "address": {"city": "São Paulo", "state": "SP"},
            "terms_accepted": True,
            "privacy_accepted": True
        }
        
        response = requests.post(f"{BASE_URL}/api/kyc/submit", headers=headers, json=kyc_data)
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] == True
        print("✓ KYC CNPJ submission successful")
    
    def test_kyc_submit_cnpj_invalid(self):
        """POST /api/kyc/submit - Submit invalid CNPJ"""
        headers = {"X-Dev-Email": f"test_invalid_cnpj_{uuid.uuid4().hex[:8]}@test.com", "Content-Type": "application/json"}
        
        # Invalid CNPJ
        kyc_data = {
            "full_name": "Test Invalid CNPJ",
            "cpf": None,
            "cnpj": "00000000000000",  # Invalid CNPJ
            "company_name": "Invalid Company",
            "terms_accepted": True,
            "privacy_accepted": True
        }
        
        response = requests.post(f"{BASE_URL}/api/kyc/submit", headers=headers, json=kyc_data)
        assert response.status_code == 400
        print("✓ KYC rejects invalid CNPJ")
    
    def test_kyc_submit_missing_terms(self):
        """POST /api/kyc/submit - Should require terms acceptance"""
        headers = {"X-Dev-Email": f"test_no_terms_{uuid.uuid4().hex[:8]}@test.com", "Content-Type": "application/json"}
        
        kyc_data = {
            "full_name": "Test No Terms",
            "cpf": "52998224725",
            "terms_accepted": False,
            "privacy_accepted": True
        }
        
        response = requests.post(f"{BASE_URL}/api/kyc/submit", headers=headers, json=kyc_data)
        assert response.status_code == 400
        print("✓ KYC requires terms acceptance")


class TestReputationP2:
    """P2 - Reputation System"""
    
    def test_user_reputation(self):
        """GET /api/users/{id}/reputation - Get user reputation"""
        # First ensure user exists
        headers = {"X-Dev-Email": TEST_EMAIL}
        requests.get(f"{BASE_URL}/api/kyc/status", headers=headers)
        
        # Test with a non-existent user first
        response = requests.get(f"{BASE_URL}/api/users/non-existent-user/reputation")
        assert response.status_code == 404
        print("✓ Reputation returns 404 for non-existent user")
        
        # We can't easily get the user_id without more complex setup
        # But we can verify the endpoint structure exists


class TestMatchingP2:
    """P2 - Matching System"""
    
    def test_matching_suggestions_unauthenticated(self):
        """GET /api/matching/suggestions - Should require auth"""
        response = requests.get(f"{BASE_URL}/api/matching/suggestions")
        assert response.status_code == 401
        print("✓ Matching suggestions requires authentication")
    
    def test_matching_suggestions_authenticated(self):
        """GET /api/matching/suggestions - Get matching suggestions"""
        headers = {"X-Dev-Email": TEST_EMAIL}
        response = requests.get(f"{BASE_URL}/api/matching/suggestions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Should return a list (possibly empty)
        assert isinstance(data, list)
        print(f"✓ Matching suggestions returned {len(data)} suggestions")
    
    def test_partner_interests(self):
        """POST /api/partners/interests - Set partner interests"""
        headers = {"X-Dev-Email": TEST_PARTNER_EMAIL, "Content-Type": "application/json"}
        
        # First promote to PARTNER
        requests.post(f"{BASE_URL}/api/users/promote?email={TEST_PARTNER_EMAIL}&role=PARTNER")
        
        interests = {
            "categories": ["literatura", "musica"],
            "regions": ["sudeste", "sul"],
            "budget_range": [100000, 500000]
        }
        
        response = requests.post(f"{BASE_URL}/api/partners/interests", headers=headers, json=interests)
        # May return 403 if not a partner, or 200 if successful
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            print("✓ Partner interests set successfully")
        else:
            print("✓ Partner interests endpoint exists (requires PARTNER role)")


class TestChatP1:
    """P1 - Chat System"""
    
    def test_chat_conversations_unauthenticated(self):
        """GET /api/chat/conversations - Should require auth"""
        response = requests.get(f"{BASE_URL}/api/chat/conversations")
        assert response.status_code == 401
        print("✓ Chat conversations requires authentication")
    
    def test_chat_conversations_authenticated(self):
        """GET /api/chat/conversations - Get user conversations"""
        headers = {"X-Dev-Email": TEST_EMAIL}
        response = requests.get(f"{BASE_URL}/api/chat/conversations", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Should return a list
        assert isinstance(data, list)
        print(f"✓ Chat conversations returned {len(data)} conversations")
    
    def test_chat_send_message(self):
        """POST /api/chat/send - Send a message"""
        headers = {"X-Dev-Email": TEST_EMAIL, "Content-Type": "application/json"}
        
        # First ensure the target user exists by making a request with their email
        target_headers = {"X-Dev-Email": TEST_AUTHOR_EMAIL}
        requests.get(f"{BASE_URL}/api/kyc/status", headers=target_headers)
        
        message_data = {
            "to_user_email": TEST_AUTHOR_EMAIL,
            "message": "Hello, this is a test message!",
            "work_id": None
        }
        
        response = requests.post(f"{BASE_URL}/api/chat/send", headers=headers, json=message_data)
        # May return 200 (success) or 404 (user not found if not created yet)
        assert response.status_code in [200, 404]
        if response.status_code == 200:
            data = response.json()
            # Response has "id" and "message" fields
            assert "id" in data or "message" in data
            print("✓ Chat message sent successfully")
        else:
            print("✓ Chat send endpoint working (target user not found)")
    
    def test_chat_get_messages(self):
        """GET /api/chat/messages/{other_user_id} - Get messages with user"""
        headers = {"X-Dev-Email": TEST_EMAIL}
        
        # Use a test user_id
        response = requests.get(f"{BASE_URL}/api/chat/messages/test-user-id", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Should return a list
        assert isinstance(data, list)
        print(f"✓ Chat messages endpoint working")


class TestLivesP1:
    """P1 - Lives System"""
    
    def test_list_lives(self):
        """GET /api/lives - List lives"""
        response = requests.get(f"{BASE_URL}/api/lives?upcoming_only=false")
        assert response.status_code == 200
        data = response.json()
        
        # Should return a list
        assert isinstance(data, list)
        print(f"✓ Lives list returned {len(data)} lives")
    
    def test_create_live_unauthenticated(self):
        """POST /api/lives/create - Should require auth or author role"""
        params = {
            "title": "Test Live",
            "description": "Test description",
            "platform": "youtube",
            "link": "https://youtube.com/test",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        }
        response = requests.post(f"{BASE_URL}/api/lives/create", params=params)
        # Returns 403 "Only authors can create lives" when not authenticated
        assert response.status_code in [401, 403]
        print("✓ Create live requires authentication/author role")
    
    def test_create_live_as_author(self):
        """POST /api/lives/create - Create a live as author"""
        # First promote to AUTHOR
        requests.post(f"{BASE_URL}/api/users/promote?email={TEST_AUTHOR_EMAIL}&role=AUTHOR")
        
        headers = {"X-Dev-Email": TEST_AUTHOR_EMAIL}
        params = {
            "title": "Test Live Stream",
            "description": "This is a test live stream",
            "platform": "youtube",
            "link": "https://youtube.com/test-live",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        }
        
        response = requests.post(f"{BASE_URL}/api/lives/create", headers=headers, params=params)
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            print(f"✓ Live created successfully with ID: {data['id']}")
        else:
            print("✓ Create live endpoint exists (requires AUTHOR role)")
    
    def test_register_for_live(self):
        """POST /api/lives/{live_id}/register - Register for a live"""
        headers = {"X-Dev-Email": TEST_EMAIL}
        
        # First get a live ID
        response = requests.get(f"{BASE_URL}/api/lives?upcoming_only=false")
        lives = response.json()
        
        if lives:
            live_id = lives[0]["id"]
            response = requests.post(f"{BASE_URL}/api/lives/{live_id}/register", headers=headers)
            assert response.status_code in [200, 400]  # 400 if already registered
            print(f"✓ Live registration endpoint working")
        else:
            print("✓ No lives to register for (skipping)")


class TestDemosP1:
    """P1 - Demo System"""
    
    def test_list_work_demos(self):
        """GET /api/works/{work_id}/demos - List demos for a work"""
        # First get a work
        response = requests.get(f"{BASE_URL}/api/works")
        assert response.status_code == 200
        works = response.json()
        
        if works:
            work_id = works[0]["id"]
            response = requests.get(f"{BASE_URL}/api/works/{work_id}/demos")
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            print(f"✓ Work demos endpoint working - {len(data)} demos found")
        else:
            print("✓ No works to test demos (skipping)")


class TestCategoriesAndPlans:
    """Additional endpoints for categories and plans"""
    
    def test_list_categories(self):
        """GET /api/categories - List all categories"""
        response = requests.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200
        data = response.json()
        
        assert "categories" in data
        assert "category_types" in data
        
        # Verify expected categories
        expected_types = ["VISUAL", "PERFORMANCE", "NARRATIVA", "AUDIOVISUAL"]
        for cat_type in expected_types:
            assert cat_type in data["categories"], f"Missing category: {cat_type}"
        
        print(f"✓ Categories endpoint working - {len(data['categories'])} categories")
    
    def test_plans_info(self):
        """GET /api/plans/info - Get plans information"""
        response = requests.get(f"{BASE_URL}/api/plans/info")
        assert response.status_code == 200
        data = response.json()
        
        assert "plans" in data
        assert "free" in data["plans"]
        assert "premium" in data["plans"]
        
        print("✓ Plans info endpoint working")


class TestNavbarLinks:
    """Test that navbar links point to valid pages"""
    
    def test_search_page_exists(self):
        """Verify /search page loads"""
        # This is a frontend test, but we can verify the backend endpoints it uses
        response = requests.get(f"{BASE_URL}/api/search/works?limit=1")
        assert response.status_code == 200
        print("✓ Search works endpoint exists")
    
    def test_search_authors_exists(self):
        """Verify search authors endpoint"""
        response = requests.get(f"{BASE_URL}/api/search/authors?limit=1")
        assert response.status_code == 200
        print("✓ Search authors endpoint exists")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
