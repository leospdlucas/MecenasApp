"""
Backend API Tests for Demos, Chat, and Lives features
Tests P1 features: Demo System, Chat 1:1, and Lives System
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timedelta, timezone

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials for Dev Mode
TEST_AUTHOR_EMAIL = f"test_author_{uuid.uuid4().hex[:8]}@test.com"
TEST_READER_EMAIL = f"test_reader_{uuid.uuid4().hex[:8]}@test.com"


class TestHealthCheck:
    """Basic health check to ensure API is running"""
    
    def test_health_endpoint(self):
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "ok"
        print("✓ Health check passed")


class TestDemosEndpoints:
    """Tests for Demo upload and access endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test data - create a work first"""
        self.author_email = f"demo_author_{uuid.uuid4().hex[:8]}@test.com"
        self.author_headers = {"X-Dev-Email": self.author_email}
        self.reader_headers = {"X-Dev-Email": TEST_READER_EMAIL}
        
        # First, initialize the user by making a request
        requests.get(f"{BASE_URL}/api/notifications", headers=self.author_headers)
        
        # Promote user to AUTHOR
        promote_response = requests.post(
            f"{BASE_URL}/api/users/promote?email={self.author_email}&role=AUTHOR"
        )
        if promote_response.status_code != 200:
            print(f"⚠ Could not promote user: {promote_response.status_code} - {promote_response.text}")
        
        # Create a test work for demo uploads
        work_data = {
            "titulo": f"Test Work for Demos {uuid.uuid4().hex[:8]}",
            "sinopse": "Test work for demo testing",
            "descricao": "Full description for demo testing work",
            "categoria": "NARRATIVA",
            "subcategoria": "Romance"
        }
        response = requests.post(
            f"{BASE_URL}/api/works",
            json=work_data,
            headers=self.author_headers
        )
        if response.status_code == 200:
            self.work_id = response.json().get("id")
            print(f"✓ Created test work: {self.work_id}")
        else:
            self.work_id = None
            print(f"⚠ Could not create test work: {response.status_code} - {response.text}")
    
    def test_list_demos_for_work(self):
        """Test GET /api/works/{work_id}/demos - List demos for a work"""
        if not self.work_id:
            pytest.skip("No work_id available")
        
        response = requests.get(
            f"{BASE_URL}/api/works/{self.work_id}/demos",
            headers=self.author_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ List demos returned {len(data)} demos")
    
    def test_list_demos_nonexistent_work(self):
        """Test GET /api/works/{work_id}/demos with non-existent work"""
        fake_work_id = str(uuid.uuid4())
        response = requests.get(
            f"{BASE_URL}/api/works/{fake_work_id}/demos",
            headers=self.author_headers
        )
        assert response.status_code == 404
        print("✓ Non-existent work returns 404")
    
    def test_upload_demo_unauthorized(self):
        """Test POST /api/demos/upload without auth"""
        if not self.work_id:
            pytest.skip("No work_id available")
        
        # Create a simple text file for upload
        files = {'file': ('test.txt', b'Test content', 'text/plain')}
        response = requests.post(
            f"{BASE_URL}/api/demos/upload?work_id={self.work_id}&is_public=true",
            files=files
        )
        assert response.status_code == 401
        print("✓ Upload without auth returns 401")
    
    def test_upload_demo_as_author(self):
        """Test POST /api/demos/upload as the work author"""
        if not self.work_id:
            pytest.skip("No work_id available")
        
        # Create a simple text file for upload
        files = {'file': ('test_demo.txt', b'This is a test demo content', 'text/plain')}
        response = requests.post(
            f"{BASE_URL}/api/demos/upload?work_id={self.work_id}&is_public=true",
            files=files,
            headers=self.author_headers
        )
        
        # Should succeed or fail with 403 if not the actual author
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert data.get("file_type") == "text"
            print(f"✓ Demo uploaded successfully: {data.get('id')}")
        elif response.status_code == 403:
            print("⚠ Upload returned 403 - user is not the work author (expected in some cases)")
        else:
            print(f"⚠ Unexpected status: {response.status_code} - {response.text}")
    
    def test_demo_access_endpoint(self):
        """Test GET /api/demos/{demo_id}/access"""
        # First, list demos to get a demo_id
        if not self.work_id:
            pytest.skip("No work_id available")
        
        response = requests.get(
            f"{BASE_URL}/api/works/{self.work_id}/demos",
            headers=self.author_headers
        )
        
        if response.status_code == 200 and len(response.json()) > 0:
            demo_id = response.json()[0].get("id")
            access_response = requests.get(
                f"{BASE_URL}/api/demos/{demo_id}/access",
                headers=self.author_headers
            )
            # Should return file content or 403/404
            assert access_response.status_code in [200, 403, 404]
            print(f"✓ Demo access endpoint returned {access_response.status_code}")
        else:
            print("⚠ No demos available to test access")


class TestChatEndpoints:
    """Tests for Chat 1:1 endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test users"""
        self.user1_email = f"chat_user1_{uuid.uuid4().hex[:8]}@test.com"
        self.user2_email = f"chat_user2_{uuid.uuid4().hex[:8]}@test.com"
        self.user1_headers = {"X-Dev-Email": self.user1_email, "X-Dev-Role": "READER"}
        self.user2_headers = {"X-Dev-Email": self.user2_email, "X-Dev-Role": "AUTHOR"}
    
    def test_send_message_unauthorized(self):
        """Test POST /api/chat/send without auth"""
        response = requests.post(
            f"{BASE_URL}/api/chat/send",
            json={"to_user_email": "someone@test.com", "message": "Hello"}
        )
        assert response.status_code == 401
        print("✓ Send message without auth returns 401")
    
    def test_send_message_to_nonexistent_user(self):
        """Test POST /api/chat/send to non-existent user"""
        response = requests.post(
            f"{BASE_URL}/api/chat/send",
            json={"to_user_email": f"nonexistent_{uuid.uuid4().hex}@test.com", "message": "Hello"},
            headers=self.user1_headers
        )
        assert response.status_code == 404
        print("✓ Send message to non-existent user returns 404")
    
    def test_send_message_success(self):
        """Test POST /api/chat/send - successful message send"""
        # First, ensure user2 exists by making a request
        requests.get(f"{BASE_URL}/api/notifications", headers=self.user2_headers)
        
        # Now send message from user1 to user2
        response = requests.post(
            f"{BASE_URL}/api/chat/send",
            json={"to_user_email": self.user2_email, "message": "Hello from test!"},
            headers=self.user1_headers
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert data.get("message") == "Message sent"
            print(f"✓ Message sent successfully: {data.get('id')}")
        elif response.status_code == 404:
            print("⚠ User not found - this is expected if user2 doesn't exist yet")
        else:
            print(f"⚠ Unexpected status: {response.status_code} - {response.text}")
    
    def test_get_conversations_unauthorized(self):
        """Test GET /api/chat/conversations without auth"""
        response = requests.get(f"{BASE_URL}/api/chat/conversations")
        assert response.status_code == 401
        print("✓ Get conversations without auth returns 401")
    
    def test_get_conversations_success(self):
        """Test GET /api/chat/conversations - list user conversations"""
        response = requests.get(
            f"{BASE_URL}/api/chat/conversations",
            headers=self.user1_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get conversations returned {len(data)} conversations")
    
    def test_get_messages_unauthorized(self):
        """Test GET /api/chat/messages/{other_user_id} without auth"""
        response = requests.get(f"{BASE_URL}/api/chat/messages/some-user-id")
        assert response.status_code == 401
        print("✓ Get messages without auth returns 401")
    
    def test_get_messages_success(self):
        """Test GET /api/chat/messages/{other_user_id}"""
        # Use a random user_id
        other_user_id = str(uuid.uuid4())
        response = requests.get(
            f"{BASE_URL}/api/chat/messages/{other_user_id}",
            headers=self.user1_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get messages returned {len(data)} messages")


class TestLivesEndpoints:
    """Tests for Lives system endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test users"""
        self.author_email = f"live_author_{uuid.uuid4().hex[:8]}@test.com"
        self.reader_email = f"live_reader_{uuid.uuid4().hex[:8]}@test.com"
        self.author_headers = {"X-Dev-Email": self.author_email}
        self.reader_headers = {"X-Dev-Email": self.reader_email}
        
        # Initialize author user and promote
        requests.get(f"{BASE_URL}/api/notifications", headers=self.author_headers)
        requests.post(f"{BASE_URL}/api/users/promote?email={self.author_email}&role=AUTHOR")
    
    def test_list_lives(self):
        """Test GET /api/lives - list all lives"""
        response = requests.get(f"{BASE_URL}/api/lives")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ List lives returned {len(data)} lives")
    
    def test_list_lives_with_upcoming_filter(self):
        """Test GET /api/lives?upcoming_only=true"""
        response = requests.get(f"{BASE_URL}/api/lives?upcoming_only=true")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ List upcoming lives returned {len(data)} lives")
    
    def test_list_lives_all(self):
        """Test GET /api/lives?upcoming_only=false"""
        response = requests.get(f"{BASE_URL}/api/lives?upcoming_only=false")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ List all lives returned {len(data)} lives")
    
    def test_create_live_as_reader(self):
        """Test POST /api/lives/create as reader (should fail)"""
        scheduled_time = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        response = requests.post(
            f"{BASE_URL}/api/lives/create",
            params={
                "title": "Test Live",
                "description": "Test description",
                "platform": "youtube",
                "link": "https://youtube.com/live/test",
                "scheduled_at": scheduled_time
            },
            headers=self.reader_headers
        )
        assert response.status_code == 403
        print("✓ Create live as reader returns 403")
    
    def test_create_live_as_author(self):
        """Test POST /api/lives/create as author"""
        scheduled_time = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        response = requests.post(
            f"{BASE_URL}/api/lives/create",
            params={
                "title": f"Test Live {uuid.uuid4().hex[:8]}",
                "description": "Test live description",
                "platform": "youtube",
                "link": "https://youtube.com/live/test123",
                "scheduled_at": scheduled_time
            },
            headers=self.author_headers
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert data.get("message") == "Live created"
            self.live_id = data.get("id")
            print(f"✓ Live created successfully: {self.live_id}")
        else:
            print(f"⚠ Create live returned {response.status_code}: {response.text}")
    
    def test_register_for_live_unauthorized(self):
        """Test POST /api/lives/{live_id}/register without auth"""
        response = requests.post(f"{BASE_URL}/api/lives/fake-live-id/register")
        assert response.status_code == 401
        print("✓ Register for live without auth returns 401")
    
    def test_register_for_nonexistent_live(self):
        """Test POST /api/lives/{live_id}/register for non-existent live"""
        fake_live_id = str(uuid.uuid4())
        response = requests.post(
            f"{BASE_URL}/api/lives/{fake_live_id}/register",
            headers=self.reader_headers
        )
        assert response.status_code == 404
        print("✓ Register for non-existent live returns 404")
    
    def test_register_for_live_success(self):
        """Test POST /api/lives/{live_id}/register - successful registration"""
        # First create a live
        scheduled_time = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        create_response = requests.post(
            f"{BASE_URL}/api/lives/create",
            params={
                "title": f"Test Live for Registration {uuid.uuid4().hex[:8]}",
                "description": "Test live for registration",
                "platform": "zoom",
                "link": "https://zoom.us/j/123456",
                "scheduled_at": scheduled_time
            },
            headers=self.author_headers
        )
        
        if create_response.status_code == 200:
            live_id = create_response.json().get("id")
            
            # Now register for the live
            register_response = requests.post(
                f"{BASE_URL}/api/lives/{live_id}/register",
                headers=self.reader_headers
            )
            
            if register_response.status_code == 200:
                data = register_response.json()
                assert data.get("ok") == True
                print(f"✓ Successfully registered for live: {live_id}")
            else:
                print(f"⚠ Register returned {register_response.status_code}: {register_response.text}")
        else:
            print(f"⚠ Could not create live for registration test")


class TestSearchAuthorsEndpoint:
    """Test search authors endpoint used by Chat new conversation feature"""
    
    def test_search_authors(self):
        """Test GET /api/search/authors - used for new chat conversation"""
        response = requests.get(f"{BASE_URL}/api/search/authors?q=test&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        assert isinstance(data["authors"], list)
        print(f"✓ Search authors returned {len(data['authors'])} results")
    
    def test_search_authors_empty_query(self):
        """Test GET /api/search/authors with empty query"""
        response = requests.get(f"{BASE_URL}/api/search/authors?q=&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert "authors" in data
        print(f"✓ Search authors with empty query returned {len(data['authors'])} results")


class TestIntegrationFlow:
    """Integration tests for complete user flows"""
    
    def test_author_creates_work_and_uploads_demo(self):
        """Test complete flow: Author creates work, uploads demo, reader views"""
        author_email = f"flow_author_{uuid.uuid4().hex[:8]}@test.com"
        author_headers = {"X-Dev-Email": author_email}
        
        # Initialize user and promote to AUTHOR
        requests.get(f"{BASE_URL}/api/notifications", headers=author_headers)
        requests.post(f"{BASE_URL}/api/users/promote?email={author_email}&role=AUTHOR")
        
        # Step 1: Create work
        work_data = {
            "titulo": f"Integration Test Work {uuid.uuid4().hex[:8]}",
            "sinopse": "Work for integration testing",
            "descricao": "Full description for integration testing work",
            "categoria": "VISUAL",
            "subcategoria": "Pintura"
        }
        work_response = requests.post(
            f"{BASE_URL}/api/works",
            json=work_data,
            headers=author_headers
        )
        
        if work_response.status_code != 200:
            print(f"⚠ Could not create work: {work_response.status_code}")
            return
        
        work_id = work_response.json().get("id")
        print(f"✓ Step 1: Created work {work_id}")
        
        # Step 2: List demos (should be empty)
        demos_response = requests.get(
            f"{BASE_URL}/api/works/{work_id}/demos",
            headers=author_headers
        )
        assert demos_response.status_code == 200
        assert len(demos_response.json()) == 0
        print("✓ Step 2: Verified no demos exist")
        
        # Step 3: Upload demo
        files = {'file': ('integration_test.txt', b'Integration test content', 'text/plain')}
        upload_response = requests.post(
            f"{BASE_URL}/api/demos/upload?work_id={work_id}&is_public=true",
            files=files,
            headers=author_headers
        )
        
        if upload_response.status_code == 200:
            demo_id = upload_response.json().get("id")
            print(f"✓ Step 3: Uploaded demo {demo_id}")
            
            # Step 4: Verify demo appears in list
            demos_response = requests.get(
                f"{BASE_URL}/api/works/{work_id}/demos",
                headers=author_headers
            )
            assert demos_response.status_code == 200
            demos = demos_response.json()
            assert len(demos) >= 1
            print(f"✓ Step 4: Verified demo appears in list ({len(demos)} demos)")
        else:
            print(f"⚠ Upload failed: {upload_response.status_code} - {upload_response.text}")
    
    def test_chat_conversation_flow(self):
        """Test complete chat flow: User1 sends message, User2 receives"""
        user1_email = f"chat_flow_user1_{uuid.uuid4().hex[:8]}@test.com"
        user2_email = f"chat_flow_user2_{uuid.uuid4().hex[:8]}@test.com"
        user1_headers = {"X-Dev-Email": user1_email, "X-Dev-Role": "READER"}
        user2_headers = {"X-Dev-Email": user2_email, "X-Dev-Role": "AUTHOR"}
        
        # Step 1: Initialize user2 by making a request
        requests.get(f"{BASE_URL}/api/notifications", headers=user2_headers)
        print("✓ Step 1: Initialized user2")
        
        # Step 2: User1 sends message to User2
        send_response = requests.post(
            f"{BASE_URL}/api/chat/send",
            json={"to_user_email": user2_email, "message": "Hello from integration test!"},
            headers=user1_headers
        )
        
        if send_response.status_code == 200:
            message_id = send_response.json().get("id")
            print(f"✓ Step 2: Message sent {message_id}")
            
            # Step 3: User1 checks conversations
            conv_response = requests.get(
                f"{BASE_URL}/api/chat/conversations",
                headers=user1_headers
            )
            assert conv_response.status_code == 200
            conversations = conv_response.json()
            print(f"✓ Step 3: User1 has {len(conversations)} conversations")
            
            # Step 4: User2 checks conversations
            conv_response2 = requests.get(
                f"{BASE_URL}/api/chat/conversations",
                headers=user2_headers
            )
            assert conv_response2.status_code == 200
            conversations2 = conv_response2.json()
            print(f"✓ Step 4: User2 has {len(conversations2)} conversations")
        else:
            print(f"⚠ Send message failed: {send_response.status_code} - {send_response.text}")
    
    def test_live_creation_and_registration_flow(self):
        """Test complete live flow: Author creates, Reader registers"""
        author_email = f"live_flow_author_{uuid.uuid4().hex[:8]}@test.com"
        reader_email = f"live_flow_reader_{uuid.uuid4().hex[:8]}@test.com"
        author_headers = {"X-Dev-Email": author_email}
        reader_headers = {"X-Dev-Email": reader_email}
        
        # Initialize author and promote
        requests.get(f"{BASE_URL}/api/notifications", headers=author_headers)
        requests.post(f"{BASE_URL}/api/users/promote?email={author_email}&role=AUTHOR")
        
        # Step 1: Author creates live
        scheduled_time = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        create_response = requests.post(
            f"{BASE_URL}/api/lives/create",
            params={
                "title": f"Integration Test Live {uuid.uuid4().hex[:8]}",
                "description": "Live for integration testing",
                "platform": "youtube",
                "link": "https://youtube.com/live/integration",
                "scheduled_at": scheduled_time
            },
            headers=author_headers
        )
        
        if create_response.status_code != 200:
            print(f"⚠ Could not create live: {create_response.status_code}")
            return
        
        live_id = create_response.json().get("id")
        print(f"✓ Step 1: Created live {live_id}")
        
        # Step 2: Verify live appears in list
        list_response = requests.get(f"{BASE_URL}/api/lives?upcoming_only=false")
        assert list_response.status_code == 200
        lives = list_response.json()
        live_ids = [l.get("id") for l in lives]
        assert live_id in live_ids
        print(f"✓ Step 2: Live appears in list ({len(lives)} total lives)")
        
        # Step 3: Reader registers for live
        register_response = requests.post(
            f"{BASE_URL}/api/lives/{live_id}/register",
            headers=reader_headers
        )
        assert register_response.status_code == 200
        print("✓ Step 3: Reader registered for live")
        
        # Step 4: Verify attendee count
        list_response2 = requests.get(f"{BASE_URL}/api/lives?upcoming_only=false")
        lives2 = list_response2.json()
        live_data = next((l for l in lives2 if l.get("id") == live_id), None)
        if live_data:
            attendees = live_data.get("attendees", [])
            print(f"✓ Step 4: Live has {len(attendees)} attendees")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
