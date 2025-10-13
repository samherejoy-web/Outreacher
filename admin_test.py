#!/usr/bin/env python3
"""
OutreachHub Admin Endpoints Test Suite
Tests all new admin management endpoints.
"""

import asyncio
import aiohttp
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AdminEndpointTester:
    def __init__(self):
        # Get backend URL from frontend .env
        self.base_url = "https://cold-outreach-gen.preview.emergentagent.com"
        try:
            with open('/app/frontend/.env', 'r') as f:
                for line in f:
                    if line.startswith('REACT_APP_BACKEND_URL='):
                        self.base_url = line.split('=')[1].strip()
                        break
        except FileNotFoundError:
            pass
        
        self.api_url = f"{self.base_url}/api"
        self.session = None
        
        # Admin credentials
        self.admin_email = "admin@outreachhub.com"
        self.admin_password = "Admin@123"
        self.admin_token = None
        
        # Regular user for testing
        self.test_email = "test@example.com"
        self.test_password = "Test123!"
        self.regular_token = None
        self.regular_user_id = None
        
        self.test_results = []

    async def setup_session(self):
        """Setup aiohttp session"""
        self.session = aiohttp.ClientSession()

    async def cleanup_session(self):
        """Cleanup aiohttp session"""
        if self.session:
            await self.session.close()

    def log_test_result(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        if success:
            logger.info(f"✅ {test_name}: PASSED")
        else:
            logger.error(f"❌ {test_name}: FAILED - {details}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details
        })

    async def make_request(self, method: str, endpoint: str, data: dict = None, headers: dict = None, use_admin: bool = False) -> tuple:
        """Make HTTP request and return (success, response_data, status_code)"""
        url = f"{self.api_url}{endpoint}"
        
        request_headers = {"Content-Type": "application/json"}
        if headers:
            request_headers.update(headers)
        
        # Use appropriate token
        if use_admin and self.admin_token:
            request_headers["Authorization"] = f"Bearer {self.admin_token}"
        elif not use_admin and self.regular_token:
            request_headers["Authorization"] = f"Bearer {self.regular_token}"
        
        try:
            async with self.session.request(method, url, json=data, headers=request_headers) as response:
                try:
                    response_data = await response.json()
                except:
                    response_data = await response.text()
                
                return response.status < 400, response_data, response.status
        except Exception as e:
            logger.error(f"Request failed: {e}")
            return False, str(e), 0

    async def setup_users(self):
        """Setup admin and regular user tokens"""
        # Login as admin
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": self.admin_email, "password": self.admin_password}
        )
        
        if success and "access_token" in response:
            self.admin_token = response["access_token"]
            logger.info("✅ Admin login successful")
        else:
            logger.error(f"❌ Admin login failed: {response}")
            return False
        
        # Login as regular user
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": self.test_email, "password": self.test_password}
        )
        
        if success and "access_token" in response:
            self.regular_token = response["access_token"]
            self.regular_user_id = response["user"]["id"]
            logger.info("✅ Regular user login successful")
        else:
            logger.error(f"❌ Regular user login failed: {response}")
            return False
        
        return True

    async def test_enhanced_stats(self):
        """Test enhanced admin stats endpoint"""
        success, response, status = await self.make_request("GET", "/admin/stats", use_admin=True)
        
        if success and isinstance(response, dict):
            required_fields = [
                "total_users", "total_campaigns", "total_emails_generated", 
                "total_revenue", "active_campaigns", "total_credits_distributed"
            ]
            
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                self.log_test_result("Enhanced Stats", True, f"All fields present: {list(response.keys())}")
                logger.info(f"Stats: {response}")
                return True
            else:
                self.log_test_result("Enhanced Stats", False, f"Missing fields: {missing_fields}")
                return False
        else:
            self.log_test_result("Enhanced Stats", False, f"Status: {status}, Response: {response}")
            return False

    async def test_user_credit_management(self):
        """Test user credit management endpoints"""
        if not self.regular_user_id:
            self.log_test_result("User Credit Management", False, "No regular user ID available")
            return False
        
        # Get initial credits
        success, response, status = await self.make_request("GET", "/users/credits", use_admin=False)
        initial_credits = response.get("credits", 0) if success else 0
        logger.info(f"Initial credits: {initial_credits}")
        
        # Test 1: Add credits
        success, response, status = await self.make_request(
            "POST", f"/admin/users/{self.regular_user_id}/add-credits?credits=50", use_admin=True
        )
        
        if not success:
            self.log_test_result("Add User Credits", False, f"Status: {status}, Response: {response}")
            return False
        
        add_credits_result = response.get("new_credits", 0)
        logger.info(f"After adding 50 credits: {add_credits_result}")
        
        # Test 2: Deduct credits
        success, response, status = await self.make_request(
            "POST", f"/admin/users/{self.regular_user_id}/deduct-credits?credits=10", use_admin=True
        )
        
        if not success:
            self.log_test_result("Deduct User Credits", False, f"Status: {status}, Response: {response}")
            return False
        
        deduct_credits_result = response.get("new_credits", 0)
        logger.info(f"After deducting 10 credits: {deduct_credits_result}")
        
        # Test 3: Update credits to specific amount
        success, response, status = await self.make_request(
            "PUT", f"/admin/users/{self.regular_user_id}/credits?credits=100", use_admin=True
        )
        
        if success and "success" in response:
            self.log_test_result("User Credit Management", True, 
                               f"Add: {add_credits_result}, Deduct: {deduct_credits_result}, Update: Success")
            return True
        else:
            self.log_test_result("User Credit Management", False, f"Update failed - Status: {status}, Response: {response}")
            return False

    async def test_user_status_management(self):
        """Test user status management"""
        if not self.regular_user_id:
            self.log_test_result("User Status Management", False, "No regular user ID available")
            return False
        
        # Test 1: Disable user
        success, response, status = await self.make_request(
            "PUT", f"/admin/users/{self.regular_user_id}/status?is_active=false", use_admin=True
        )
        
        if not success:
            self.log_test_result("User Status Management", False, f"Disable failed - Status: {status}, Response: {response}")
            return False
        
        logger.info(f"User disabled: {response}")
        
        # Test 2: Try to login with disabled user (should fail)
        success_login, response_login, status_login = await self.make_request(
            "POST", "/auth/login",
            {"email": self.test_email, "password": self.test_password}
        )
        
        logger.info(f"Login attempt with disabled user: Success={success_login}, Status={status_login}")
        
        # Test 3: Re-enable user
        success_enable, response_enable, status_enable = await self.make_request(
            "PUT", f"/admin/users/{self.regular_user_id}/status?is_active=true", use_admin=True
        )
        
        logger.info(f"User re-enabled: {response_enable}")
        
        if success and success_enable and not success_login:
            self.log_test_result("User Status Management", True, 
                               "User disabled, login blocked, then re-enabled successfully")
            return True
        else:
            self.log_test_result("User Status Management", False, 
                               f"Disable: {success}, Login blocked: {not success_login}, Enable: {success_enable}")
            return False

    async def test_transaction_history(self):
        """Test transaction history endpoint"""
        success, response, status = await self.make_request("GET", "/admin/transactions", use_admin=True)
        
        if success and isinstance(response, list):
            self.log_test_result("Transaction History", True, f"Retrieved {len(response)} transactions")
            return True
        else:
            self.log_test_result("Transaction History", False, f"Status: {status}, Response: {response}")
            return False

    async def test_seo_settings(self):
        """Test SEO settings endpoints"""
        # Test 1: Get SEO settings
        success, response, status = await self.make_request("GET", "/admin/seo", use_admin=True)
        
        if not success:
            self.log_test_result("SEO Settings", False, f"Get SEO failed - Status: {status}, Response: {response}")
            return False
        
        logger.info(f"Current SEO settings: {response}")
        
        # Test 2: Update SEO settings
        seo_data = {
            "meta_title": "OutreachHub - Test Title",
            "meta_description": "Test description for OutreachHub platform",
            "meta_keywords": ["email", "outreach", "automation", "test"],
            "og_image": "https://example.com/test-image.jpg"
        }
        
        success_update, response_update, status_update = await self.make_request(
            "PUT", "/admin/seo", seo_data, use_admin=True
        )
        
        if not success_update:
            self.log_test_result("SEO Settings", False, f"Update failed - Status: {status_update}, Response: {response_update}")
            return False
        
        logger.info(f"SEO settings updated: {response_update}")
        
        # Test 3: Verify update by getting settings again
        success_verify, response_verify, status_verify = await self.make_request("GET", "/admin/seo", use_admin=True)
        
        if success and success_update and success_verify:
            # Check if the updated data matches
            if response_verify.get("meta_title") == seo_data["meta_title"]:
                self.log_test_result("SEO Settings", True, "Get, Update, and Verify successful")
                return True
            else:
                self.log_test_result("SEO Settings", False, "Update verification failed")
                return False
        else:
            self.log_test_result("SEO Settings", False, 
                               f"Get: {success}, Update: {success_update}, Verify: {success_verify}")
            return False

    async def test_admin_role_protection(self):
        """Test that admin endpoints require admin role"""
        # Use regular user token (should fail)
        success, response, status = await self.make_request("GET", "/admin/stats", use_admin=False)
        
        if not success and status == 403:
            self.log_test_result("Admin Role Protection", True, "Regular user correctly blocked from admin endpoints")
            return True
        else:
            self.log_test_result("Admin Role Protection", False, 
                               f"Regular user not blocked - Status: {status}, Response: {response}")
            return False

    async def run_all_tests(self):
        """Run all admin endpoint tests"""
        logger.info("🚀 Starting OutreachHub Admin Endpoints Tests")
        logger.info(f"Backend URL: {self.api_url}")
        
        await self.setup_session()
        
        try:
            # Setup users
            if not await self.setup_users():
                logger.error("❌ Failed to setup users")
                return
            
            # Run admin tests
            logger.info("\n👑 Testing Admin Endpoints...")
            await self.test_enhanced_stats()
            await self.test_user_credit_management()
            await self.test_user_status_management()
            await self.test_transaction_history()
            await self.test_seo_settings()
            await self.test_admin_role_protection()
            
        finally:
            await self.cleanup_session()
        
        # Print summary
        self.print_test_summary()

    def print_test_summary(self):
        """Print test summary"""
        logger.info("\n" + "="*60)
        logger.info("📊 ADMIN ENDPOINTS TEST SUMMARY")
        logger.info("="*60)
        
        passed = sum(1 for result in self.test_results if result["success"])
        failed = sum(1 for result in self.test_results if not result["success"])
        
        for result in self.test_results:
            status = "✅" if result["success"] else "❌"
            logger.info(f"{status} {result['test']}")
            if not result["success"] and result["details"]:
                logger.error(f"   Details: {result['details']}")
        
        logger.info("-" * 60)
        logger.info(f"🎯 TOTAL: {passed} passed, {failed} failed")
        
        if failed == 0:
            logger.info("🎉 ALL ADMIN TESTS PASSED!")
        else:
            logger.error(f"⚠️  {failed} ADMIN TESTS FAILED")
        
        logger.info("="*60)


async def main():
    """Main test function"""
    tester = AdminEndpointTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())