#!/usr/bin/env python3
"""
Backend API Testing for Mecenas Platform
Tests the newly implemented APIs as requested in the review.
"""

import requests
import json
import sys
from typing import Dict, Any

# Backend URL from frontend/.env
BASE_URL = "https://component-split-47.preview.emergentagent.com/api"

class MecenasAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.results = []
        
    def log_result(self, test_name: str, success: bool, details: str, response_data: Any = None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if not success or response_data:
            print(f"   Details: {details}")
            if response_data:
                print(f"   Response: {json.dumps(response_data, indent=2)}")
        print()
        
        self.results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "response": response_data
        })
    
    def test_categories_api(self):
        """Test Categories API endpoints"""
        print("=== Testing Categories API ===")
        
        # Test 1: GET /api/categories
        try:
            response = self.session.get(f"{self.base_url}/categories")
            if response.status_code == 200:
                data = response.json()
                categories = data.get("categories", {})
                expected_categories = ["VISUAL", "PERFORMANCE", "NARRATIVA", "AUDIOVISUAL"]
                
                if all(cat in categories for cat in expected_categories):
                    self.log_result(
                        "GET /api/categories", 
                        True, 
                        f"All expected categories found: {expected_categories}",
                        data
                    )
                else:
                    missing = [cat for cat in expected_categories if cat not in categories]
                    self.log_result(
                        "GET /api/categories", 
                        False, 
                        f"Missing categories: {missing}",
                        data
                    )
            else:
                self.log_result(
                    "GET /api/categories", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}"
                )
        except Exception as e:
            self.log_result("GET /api/categories", False, f"Exception: {str(e)}")
        
        # Test 2: GET /api/categories/VISUAL/subcategories
        try:
            response = self.session.get(f"{self.base_url}/categories/VISUAL/subcategories")
            if response.status_code == 200:
                data = response.json()
                subcategories = data.get("subcategories", [])
                
                if isinstance(subcategories, list) and len(subcategories) > 0:
                    self.log_result(
                        "GET /api/categories/VISUAL/subcategories", 
                        True, 
                        f"Found {len(subcategories)} subcategories",
                        data
                    )
                else:
                    self.log_result(
                        "GET /api/categories/VISUAL/subcategories", 
                        False, 
                        "No subcategories found or invalid format",
                        data
                    )
            else:
                self.log_result(
                    "GET /api/categories/VISUAL/subcategories", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}"
                )
        except Exception as e:
            self.log_result("GET /api/categories/VISUAL/subcategories", False, f"Exception: {str(e)}")
    
    def test_plans_api(self):
        """Test Plans API endpoints"""
        print("=== Testing Plans API ===")
        
        try:
            response = self.session.get(f"{self.base_url}/plans/info")
            if response.status_code == 200:
                data = response.json()
                plans = data.get("plans", {})
                
                if "free" in plans and "premium" in plans:
                    free_plan = plans["free"]
                    premium_plan = plans["premium"]
                    
                    # Check if free plan has expected structure
                    free_valid = (
                        "platform_fee_percent" in free_plan and
                        "limits" in free_plan and
                        "features" in free_plan
                    )
                    
                    # Check if premium plan has expected structure
                    premium_valid = (
                        "platform_fee_percent" in premium_plan and
                        "features" in premium_plan and
                        "prices" in premium_plan
                    )
                    
                    if free_valid and premium_valid:
                        self.log_result(
                            "GET /api/plans/info", 
                            True, 
                            "Both free and premium plans found with correct structure",
                            data
                        )
                    else:
                        self.log_result(
                            "GET /api/plans/info", 
                            False, 
                            f"Invalid plan structure - Free valid: {free_valid}, Premium valid: {premium_valid}",
                            data
                        )
                else:
                    self.log_result(
                        "GET /api/plans/info", 
                        False, 
                        "Missing free or premium plan information",
                        data
                    )
            else:
                self.log_result(
                    "GET /api/plans/info", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}"
                )
        except Exception as e:
            self.log_result("GET /api/plans/info", False, f"Exception: {str(e)}")
    
    def test_email_notifications_api(self):
        """Test Email Notifications API"""
        print("=== Testing Email Notifications API ===")
        
        try:
            headers = {"X-Dev-Email": "test@example.com"}
            response = self.session.get(f"{self.base_url}/notifications/email/preferences", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                self.log_result(
                    "GET /api/notifications/email/preferences", 
                    True, 
                    "Email preferences retrieved successfully",
                    data
                )
            else:
                self.log_result(
                    "GET /api/notifications/email/preferences", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}"
                )
        except Exception as e:
            self.log_result("GET /api/notifications/email/preferences", False, f"Exception: {str(e)}")
    
    def test_admin_dashboard(self):
        """Test Admin Dashboard (requires ADMIN role)"""
        print("=== Testing Admin Dashboard ===")
        
        # Step 0: Create user first by making a request that uses get_current_user dependency
        try:
            headers = {"X-Dev-Email": "admin@test.com"}
            # Use the email preferences endpoint to trigger user creation
            self.session.get(f"{self.base_url}/notifications/email/preferences", headers=headers)
        except:
            pass  # Ignore any errors, just trying to create the user
        
        # Step 1: Promote user to ADMIN
        try:
            promote_url = f"{self.base_url}/users/promote"
            params = {"email": "admin@test.com", "role": "ADMIN"}
            response = self.session.post(promote_url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("ok") and "ADMIN" in data.get("roles", []):
                    self.log_result(
                        "POST /api/users/promote (ADMIN)", 
                        True, 
                        "User successfully promoted to ADMIN",
                        data
                    )
                    
                    # Step 2: Test admin dashboard access
                    headers = {"X-Dev-Email": "admin@test.com"}
                    dashboard_response = self.session.get(f"{self.base_url}/admin/dashboard", headers=headers)
                    
                    if dashboard_response.status_code == 200:
                        dashboard_data = dashboard_response.json()
                        if "stats" in dashboard_data:
                            self.log_result(
                                "GET /api/admin/dashboard", 
                                True, 
                                "Admin dashboard accessed successfully",
                                dashboard_data
                            )
                        else:
                            self.log_result(
                                "GET /api/admin/dashboard", 
                                False, 
                                "Dashboard response missing stats",
                                dashboard_data
                            )
                    else:
                        self.log_result(
                            "GET /api/admin/dashboard", 
                            False, 
                            f"HTTP {dashboard_response.status_code}: {dashboard_response.text}"
                        )
                else:
                    self.log_result(
                        "POST /api/users/promote (ADMIN)", 
                        False, 
                        "User promotion failed or ADMIN role not assigned",
                        data
                    )
            else:
                self.log_result(
                    "POST /api/users/promote (ADMIN)", 
                    False, 
                    f"HTTP {response.status_code}: {response.text}"
                )
        except Exception as e:
            self.log_result("Admin Dashboard Test", False, f"Exception: {str(e)}")
    
    def test_google_oauth_endpoint(self):
        """Test Google OAuth endpoint existence"""
        print("=== Testing Google OAuth Endpoint ===")
        
        try:
            # Test with empty session_id to check if endpoint exists
            response = self.session.post(f"{self.base_url}/auth/google/session", json={"session_id": ""})
            
            # We expect this to fail with 400/401/422, but not 404 (which would mean endpoint doesn't exist)
            if response.status_code == 404:
                self.log_result(
                    "POST /api/auth/google/session (endpoint check)", 
                    False, 
                    "Endpoint not found (404)",
                    {"status_code": response.status_code, "response": response.text}
                )
            else:
                # Any other status code means the endpoint exists
                self.log_result(
                    "POST /api/auth/google/session (endpoint check)", 
                    True, 
                    f"Endpoint exists (returned {response.status_code})",
                    {"status_code": response.status_code, "response": response.text}
                )
        except Exception as e:
            self.log_result("POST /api/auth/google/session (endpoint check)", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all API tests"""
        print(f"🚀 Starting Mecenas API Tests")
        print(f"Base URL: {self.base_url}")
        print("=" * 50)
        
        self.test_categories_api()
        self.test_plans_api()
        self.test_email_notifications_api()
        self.test_admin_dashboard()
        self.test_google_oauth_endpoint()
        
        # Summary
        print("=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        
        passed = sum(1 for r in self.results if r["success"])
        total = len(self.results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total)*100:.1f}%")
        
        if total - passed > 0:
            print("\n❌ Failed Tests:")
            for result in self.results:
                if not result["success"]:
                    print(f"  - {result['test']}: {result['details']}")
        
        return passed == total

if __name__ == "__main__":
    tester = MecenasAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)