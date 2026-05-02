#!/usr/bin/env python3
"""
Review Request Testing - Mecenas Platform
Tests the specific endpoints mentioned in the review request.
"""

import requests
import json
import sys
from typing import Dict, Any, Optional

# Backend URL from frontend/.env
BASE_URL = "https://component-split-47.preview.emergentagent.com/api"

class ReviewAPITester:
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
    
    def test_plans_info(self):
        """Test 1: GET /api/plans/info"""
        print("=== Test 1: GET /api/plans/info ===")
        
        try:
            response = self.session.get(f"{self.base_url}/plans/info")
            if response.status_code == 200:
                data = response.json()
                plans = data.get("plans", {})
                
                # Check structure
                has_free = "free" in plans
                has_premium = "premium" in plans
                
                if has_free and has_premium:
                    free_plan = plans["free"]
                    premium_plan = plans["premium"]
                    
                    # Validate free plan structure
                    free_valid = all(key in free_plan for key in ["name", "platform_fee_percent", "limits", "features"])
                    
                    # Validate premium plan structure  
                    premium_valid = all(key in premium_plan for key in ["name", "platform_fee_percent", "features", "prices"])
                    
                    if free_valid and premium_valid:
                        self.log_result(
                            "GET /api/plans/info", 
                            True, 
                            f"Plans info retrieved successfully. Free plan fee: {free_plan.get('platform_fee_percent')}%, Premium plan fee: {premium_plan.get('platform_fee_percent')}%",
                            data
                        )
                    else:
                        self.log_result(
                            "GET /api/plans/info", 
                            False, 
                            f"Invalid plan structure. Free valid: {free_valid}, Premium valid: {premium_valid}",
                            data
                        )
                else:
                    self.log_result(
                        "GET /api/plans/info", 
                        False, 
                        f"Missing plans. Has free: {has_free}, Has premium: {has_premium}",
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
    
    def test_categories(self):
        """Test 2: GET /api/categories"""
        print("=== Test 2: GET /api/categories ===")
        
        try:
            response = self.session.get(f"{self.base_url}/categories")
            if response.status_code == 200:
                data = response.json()
                categories = data.get("categories", {})
                expected_categories = ["VISUAL", "PERFORMANCE", "NARRATIVA", "AUDIOVISUAL"]
                
                missing_categories = [cat for cat in expected_categories if cat not in categories]
                
                if not missing_categories:
                    # Check subcategories for each category
                    subcategory_counts = {}
                    for cat_name, cat_data in categories.items():
                        subcats = cat_data.get("subcategories", [])
                        subcategory_counts[cat_name] = len(subcats)
                    
                    self.log_result(
                        "GET /api/categories", 
                        True, 
                        f"All expected categories found with subcategories: {subcategory_counts}",
                        data
                    )
                else:
                    self.log_result(
                        "GET /api/categories", 
                        False, 
                        f"Missing categories: {missing_categories}",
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
    
    def test_author_metrics(self):
        """Test 3: GET /api/author/metrics?period=month with AUTHOR role"""
        print("=== Test 3: GET /api/author/metrics?period=month ===")
        
        # First create/promote user to AUTHOR
        try:
            # Create user by calling an endpoint that uses get_current_user
            headers = {"X-Dev-Email": "autor@teste.com"}
            self.session.get(f"{self.base_url}/notifications/email/preferences", headers=headers)
            
            # Promote to AUTHOR
            promote_response = self.session.post(
                f"{self.base_url}/users/promote",
                params={"email": "autor@teste.com", "role": "AUTHOR"}
            )
            
            if promote_response.status_code == 200:
                promote_data = promote_response.json()
                if "AUTHOR" in promote_data.get("roles", []):
                    print("   ✓ User promoted to AUTHOR successfully")
                    
                    # Now test the metrics endpoint
                    metrics_response = self.session.get(
                        f"{self.base_url}/author/metrics?period=month",
                        headers=headers
                    )
                    
                    if metrics_response.status_code == 200:
                        metrics_data = metrics_response.json()
                        
                        # Check expected structure
                        expected_keys = ["summary", "timeline", "top_donors", "by_campaign", "by_category"]
                        has_all_keys = all(key in metrics_data for key in expected_keys)
                        
                        if has_all_keys:
                            summary = metrics_data.get("summary", {})
                            self.log_result(
                                "GET /api/author/metrics?period=month", 
                                True, 
                                f"Author metrics retrieved successfully. Summary: {summary}",
                                metrics_data
                            )
                        else:
                            missing_keys = [key for key in expected_keys if key not in metrics_data]
                            self.log_result(
                                "GET /api/author/metrics?period=month", 
                                False, 
                                f"Missing keys in response: {missing_keys}",
                                metrics_data
                            )
                    else:
                        self.log_result(
                            "GET /api/author/metrics?period=month", 
                            False, 
                            f"HTTP {metrics_response.status_code}: {metrics_response.text}"
                        )
                else:
                    self.log_result(
                        "GET /api/author/metrics?period=month", 
                        False, 
                        "Failed to promote user to AUTHOR role",
                        promote_data
                    )
            else:
                self.log_result(
                    "GET /api/author/metrics?period=month", 
                    False, 
                    f"Failed to promote user: HTTP {promote_response.status_code}: {promote_response.text}"
                )
        except Exception as e:
            self.log_result("GET /api/author/metrics?period=month", False, f"Exception: {str(e)}")
    
    def test_campaign_perks(self):
        """Test 4 & 5: Campaign Perks endpoints"""
        print("=== Test 4 & 5: Campaign Perks Endpoints ===")
        
        # First check if there are any campaigns
        try:
            # We need to create a campaign first, but that requires a work
            # Let's check if there are existing campaigns first
            headers = {"X-Dev-Email": "autor@teste.com"}
            
            # Try to get campaigns (this endpoint might not exist, but let's see)
            # Since we don't have a direct campaigns list endpoint, let's try to create a work and campaign
            
            # First create a work
            work_data = {
                "titulo": "Obra de Teste para Perks",
                "categoria": "NARRATIVA",
                "subcategoria": "Romance",
                "descricao": "Uma obra criada especificamente para testar os endpoints de perks"
            }
            
            work_response = self.session.post(
                f"{self.base_url}/works",
                json=work_data,
                headers=headers
            )
            
            if work_response.status_code == 200:
                work_result = work_response.json()
                work_id = work_result.get("id")
                print(f"   ✓ Work created with ID: {work_id}")
                
                # Now create a campaign
                campaign_data = {
                    "work_id": work_id,
                    "meta_brl": 100000,  # R$ 1000
                    "min_pledge_brl": 5000,  # R$ 50
                    "deadline_days": 30
                }
                
                campaign_response = self.session.post(
                    f"{self.base_url}/campaigns",
                    json=campaign_data,
                    headers=headers
                )
                
                if campaign_response.status_code == 200:
                    campaign_result = campaign_response.json()
                    campaign_id = campaign_result.get("id")
                    print(f"   ✓ Campaign created with ID: {campaign_id}")
                    
                    # Test GET /api/campaigns/{id}/perks (should be empty initially)
                    get_perks_response = self.session.get(f"{self.base_url}/campaigns/{campaign_id}/perks")
                    
                    if get_perks_response.status_code == 200:
                        get_perks_data = get_perks_response.json()
                        initial_perks = get_perks_data.get("perks", [])
                        
                        self.log_result(
                            "GET /api/campaigns/{id}/perks", 
                            True, 
                            f"Campaign perks retrieved successfully. Initial perks count: {len(initial_perks)}",
                            get_perks_data
                        )
                        
                        # Test POST /api/campaigns/{id}/perks
                        perks_data = {
                            "perks": [
                                {
                                    "tier_name": "Bronze",
                                    "min_amount_brl": 5000,
                                    "rewards": ["Agradecimento"],
                                    "badge_emoji": "🥉",
                                    "color": "#CD7F32"
                                }
                            ]
                        }
                        
                        post_perks_response = self.session.post(
                            f"{self.base_url}/campaigns/{campaign_id}/perks",
                            json=perks_data,
                            headers=headers
                        )
                        
                        if post_perks_response.status_code == 200:
                            post_perks_data = post_perks_response.json()
                            created_perks = post_perks_data.get("perks", [])
                            
                            if len(created_perks) > 0 and created_perks[0].get("tier_name") == "Bronze":
                                self.log_result(
                                    "POST /api/campaigns/{id}/perks", 
                                    True, 
                                    f"Campaign perks created successfully. Created {len(created_perks)} perk(s)",
                                    post_perks_data
                                )
                                
                                # Verify the perks were saved by getting them again
                                verify_response = self.session.get(f"{self.base_url}/campaigns/{campaign_id}/perks")
                                if verify_response.status_code == 200:
                                    verify_data = verify_response.json()
                                    saved_perks = verify_data.get("perks", [])
                                    
                                    if len(saved_perks) > 0:
                                        self.log_result(
                                            "Verify perks persistence", 
                                            True, 
                                            f"Perks successfully persisted. Found {len(saved_perks)} saved perk(s)",
                                            verify_data
                                        )
                                    else:
                                        self.log_result(
                                            "Verify perks persistence", 
                                            False, 
                                            "Perks were not persisted correctly"
                                        )
                            else:
                                self.log_result(
                                    "POST /api/campaigns/{id}/perks", 
                                    False, 
                                    "Perks creation failed or incorrect data returned",
                                    post_perks_data
                                )
                        else:
                            self.log_result(
                                "POST /api/campaigns/{id}/perks", 
                                False, 
                                f"HTTP {post_perks_response.status_code}: {post_perks_response.text}"
                            )
                    else:
                        self.log_result(
                            "GET /api/campaigns/{id}/perks", 
                            False, 
                            f"HTTP {get_perks_response.status_code}: {get_perks_response.text}"
                        )
                else:
                    self.log_result(
                        "Campaign creation for perks test", 
                        False, 
                        f"Failed to create campaign: HTTP {campaign_response.status_code}: {campaign_response.text}"
                    )
            else:
                self.log_result(
                    "Work creation for perks test", 
                    False, 
                    f"Failed to create work: HTTP {work_response.status_code}: {work_response.text}"
                )
                
        except Exception as e:
            self.log_result("Campaign Perks Test", False, f"Exception: {str(e)}")
    
    def run_review_tests(self):
        """Run all review-requested tests"""
        print(f"🎯 Starting Review Request API Tests")
        print(f"Base URL: {self.base_url}")
        print("=" * 60)
        
        self.test_plans_info()
        self.test_categories()
        self.test_author_metrics()
        self.test_campaign_perks()
        
        # Summary
        print("=" * 60)
        print("📊 REVIEW TEST SUMMARY")
        print("=" * 60)
        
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
        else:
            print("\n🎉 All tests passed!")
        
        return passed == total

if __name__ == "__main__":
    tester = ReviewAPITester()
    success = tester.run_review_tests()
    sys.exit(0 if success else 1)