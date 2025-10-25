#!/usr/bin/env python3
"""
OutreachHub Backend API Test Suite
Tests all backend functionality including authentication, credits, API keys, campaigns, and integrations.
"""

import asyncio
import aiohttp
import json
import time
import os
from typing import Dict, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OutreachHubTester:
    def __init__(self):
        # Get backend URL from frontend .env
        self.base_url = "https://api-redirect-fix.preview.emergentagent.com"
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
        self.auth_token = None
        self.api_key = None
        self.user_id = None
        self.campaign_id = None
        
        # Test data
        self.test_email = "test@example.com"
        self.test_password = "Test123!"
        
        # OTP test data
        self.otp_test_email = "otptest@example.com"
        self.otp_test_password = "OTPTest123!"
        self.otp_new_password = "NewOTPTest123!"
        self.mongo_client = None
        
        # Test recipients with email addresses for Gmail integration testing
        self.test_recipients = [
            {
                "first_name": "Elad",
                "last_name": "Moshe",
                "email": "elad.moshe@microsoft.com",
                "company_domain": "microsoft.com",
                "linkedin_url": "https://www.linkedin.com/in/elad-moshe-05a90413/",
                "job_title": "Software Engineer",
                "industry": "Technology"
            },
            {
                "first_name": "Jonathan",
                "last_name": "Myrvik",
                "email": "jonathan.myrvik@google.com",
                "company_domain": "google.com",
                "linkedin_url": "https://www.linkedin.com/in/jonathan-myrvik-3baa01109",
                "job_title": "Product Manager",
                "industry": "Technology"
            }
        ]
        
        self.test_results = {
            "authentication": {"passed": 0, "failed": 0, "details": []},
            "otp_authentication": {"passed": 0, "failed": 0, "details": []},
            "credits_and_plans": {"passed": 0, "failed": 0, "details": []},
            "api_keys": {"passed": 0, "failed": 0, "details": []},
            "campaigns": {"passed": 0, "failed": 0, "details": []},
            "integrations": {"passed": 0, "failed": 0, "details": []},
            "redis_worker": {"passed": 0, "failed": 0, "details": []},
            "admin_endpoints": {"passed": 0, "failed": 0, "details": []},
            "csv_upload": {"passed": 0, "failed": 0, "details": []},
            "email_generation": {"passed": 0, "failed": 0, "details": []},
            "gmail_integration": {"passed": 0, "failed": 0, "details": []}
        }
        
        # Admin credentials
        self.admin_email = "admin@outreachhub.com"
        self.admin_password = "Admin@123"
        self.admin_token = None
        self.regular_user_id = None

    async def setup_session(self):
        """Setup aiohttp session"""
        self.session = aiohttp.ClientSession()

    async def cleanup_session(self):
        """Cleanup aiohttp session"""
        if self.session:
            await self.session.close()

    def log_test_result(self, category: str, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        if success:
            self.test_results[category]["passed"] += 1
            logger.info(f"✅ {test_name}: PASSED")
        else:
            self.test_results[category]["failed"] += 1
            logger.error(f"❌ {test_name}: FAILED - {details}")
        
        self.test_results[category]["details"].append({
            "test": test_name,
            "success": success,
            "details": details
        })

    async def make_request(self, method: str, endpoint: str, data: Dict = None, headers: Dict = None, use_api_key: bool = False) -> tuple:
        """Make HTTP request and return (success, response_data, status_code)"""
        url = f"{self.api_url}{endpoint}"
        
        request_headers = {"Content-Type": "application/json"}
        if headers:
            request_headers.update(headers)
        
        if use_api_key and self.api_key:
            request_headers["X-API-Key"] = self.api_key
        elif self.auth_token and not use_api_key:
            request_headers["Authorization"] = f"Bearer {self.auth_token}"
        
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

    # ==================== AUTHENTICATION TESTS ====================
    
    async def test_user_registration(self):
        """Test user registration"""
        # First, try to delete existing user (ignore if fails)
        try:
            await self.cleanup_test_user()
        except:
            pass
        
        success, response, status = await self.make_request(
            "POST", "/auth/register",
            {"email": self.test_email, "password": self.test_password}
        )
        
        if success and "access_token" in response:
            self.auth_token = response["access_token"]
            self.user_id = response["user"]["id"]
            self.log_test_result("authentication", "User Registration", True)
            return True
        else:
            self.log_test_result("authentication", "User Registration", False, f"Status: {status}, Response: {response}")
            return False

    async def test_user_login(self):
        """Test user login"""
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": self.test_email, "password": self.test_password}
        )
        
        if success and "access_token" in response:
            self.auth_token = response["access_token"]
            self.user_id = response["user"]["id"]
            self.log_test_result("authentication", "User Login", True)
            return True
        else:
            self.log_test_result("authentication", "User Login", False, f"Status: {status}, Response: {response}")
            return False

    async def test_get_current_user(self):
        """Test /api/auth/me endpoint"""
        success, response, status = await self.make_request("GET", "/auth/me")
        
        if success and "email" in response and response["email"] == self.test_email:
            self.log_test_result("authentication", "Get Current User", True)
            return True
        else:
            self.log_test_result("authentication", "Get Current User", False, f"Status: {status}, Response: {response}")
            return False

    # ==================== CRITICAL OTP SECURITY FIX TESTS ====================
    
    async def test_legacy_register_endpoint_blocked(self):
        """Test that legacy /auth/register endpoint is blocked (CRITICAL SECURITY FIX)"""
        success, response, status = await self.make_request(
            "POST", "/auth/register",
            {"email": "legacy@test.com", "password": "LegacyTest123!"}
        )
        
        # Should return 410 error (Gone) or be completely blocked
        if status == 410 or (not success and status >= 400):
            self.log_test_result("otp_authentication", "Legacy Register Endpoint Blocked", True, 
                               f"✅ SECURITY FIX: Legacy endpoint blocked with status {status}")
            return True
        else:
            self.log_test_result("otp_authentication", "Legacy Register Endpoint Blocked", False, 
                               f"❌ SECURITY RISK: Legacy endpoint still accessible - Status: {status}, Response: {response}")
            return False
    
    async def test_otp_registration_flow_complete(self):
        """Test complete OTP registration flow (2-step) - CRITICAL SECURITY FIX"""
        timestamp = int(time.time())
        test_email = f"test-otp-{timestamp}@test.com"
        test_password = "TestPassword123"
        
        # Cleanup any existing user
        await self.cleanup_test_user_by_email(test_email)
        
        # STEP 1: Request OTP registration
        success1, response1, status1 = await self.make_request(
            "POST", "/auth/register-request",
            {"email": test_email, "password": test_password}
        )
        
        if not success1:
            self.log_test_result("otp_authentication", "OTP Registration Flow - Step 1", False, 
                               f"Registration request failed: {status1}, {response1}")
            return False
        
        await asyncio.sleep(2)  # Wait for OTP generation
        
        # Get OTP from database
        otp = await self.get_otp_from_database(test_email, "registration")
        
        if not otp:
            self.log_test_result("otp_authentication", "OTP Registration Flow - Step 2", False, 
                               "Could not retrieve OTP from database")
            return False
        
        # STEP 2: Verify OTP and complete registration
        success2, response2, status2 = await self.make_request(
            "POST", "/auth/register-verify",
            {"email": test_email, "otp": otp}
        )
        
        if success2 and "access_token" in response2 and "user" in response2:
            # Verify user gets 20 free credits
            temp_token = self.auth_token
            self.auth_token = response2["access_token"]
            
            credits_success, credits_response, _ = await self.make_request("GET", "/users/credits")
            credits = credits_response.get("credits", 0) if credits_success else 0
            
            self.auth_token = temp_token
            
            if credits == 20:
                self.log_test_result("otp_authentication", "OTP Registration Flow Complete", True, 
                                   f"✅ SECURITY FIX: User registered via OTP with JWT token and 20 free credits")
                await self.cleanup_test_user_by_email(test_email)
                return True
            else:
                self.log_test_result("otp_authentication", "OTP Registration Flow Complete", False, 
                                   f"User registered but credits incorrect: {credits}")
                await self.cleanup_test_user_by_email(test_email)
                return False
        else:
            self.log_test_result("otp_authentication", "OTP Registration Flow Complete", False, 
                               f"OTP verification failed: {status2}, {response2}")
            await self.cleanup_test_user_by_email(test_email)
            return False
    
    async def test_invalid_otp_scenarios(self):
        """Test invalid OTP scenarios - CRITICAL SECURITY FIX"""
        timestamp = int(time.time())
        test_email = f"invalid-otp-{timestamp}@test.com"
        
        # Setup registration request first
        await self.cleanup_test_user_by_email(test_email)
        await self.make_request(
            "POST", "/auth/register-request",
            {"email": test_email, "password": "TestPassword123"}
        )
        
        await asyncio.sleep(1)
        
        # Test 1: Wrong OTP
        success1, response1, status1 = await self.make_request(
            "POST", "/auth/register-verify",
            {"email": test_email, "otp": "000000"}
        )
        
        # Test 2: OTP for different email
        success2, response2, status2 = await self.make_request(
            "POST", "/auth/register-verify",
            {"email": "different@test.com", "otp": "123456"}
        )
        
        # Test 3: Get correct OTP and use it, then try to use it again
        correct_otp = await self.get_otp_from_database(test_email, "registration")
        if correct_otp:
            # Use OTP once (should succeed)
            success3a, response3a, status3a = await self.make_request(
                "POST", "/auth/register-verify",
                {"email": test_email, "otp": correct_otp}
            )
            
            # Try to use same OTP again (should fail)
            success3b, response3b, status3b = await self.make_request(
                "POST", "/auth/register-verify",
                {"email": test_email, "otp": correct_otp}
            )
        else:
            success3a, success3b = False, False
            status3a, status3b = 0, 0
            response3a, response3b = "No OTP found", "No OTP found"
        
        await self.cleanup_test_user_by_email(test_email)
        
        # All invalid scenarios should fail with 400 status
        invalid_tests_passed = (
            not success1 and status1 == 400 and
            not success2 and status2 == 400 and
            success3a and not success3b and status3b == 400
        )
        
        if invalid_tests_passed:
            self.log_test_result("otp_authentication", "Invalid OTP Scenarios", True, 
                               "✅ All invalid OTP scenarios properly rejected")
            return True
        else:
            self.log_test_result("otp_authentication", "Invalid OTP Scenarios", False, 
                               f"Invalid OTP handling failed - Wrong: {status1}, Different email: {status2}, Reuse: {status3b}")
            return False
    
    async def test_backend_logs_debug_info(self):
        """Test that backend logs show enhanced OTP debug information"""
        timestamp = int(time.time())
        test_email = f"debug-logs-{timestamp}@test.com"
        
        await self.cleanup_test_user_by_email(test_email)
        
        # Trigger OTP verification to generate logs
        await self.make_request(
            "POST", "/auth/register-request",
            {"email": test_email, "password": "TestPassword123"}
        )
        
        await asyncio.sleep(1)
        
        # Try to verify with wrong OTP to trigger debug logs
        await self.make_request(
            "POST", "/auth/register-verify",
            {"email": test_email, "otp": "000000"}
        )
        
        # Check backend logs for debug information
        try:
            with open('/var/log/supervisor/backend.err.log', 'r') as f:
                logs = f.read()
            
            # Look for enhanced logging patterns
            debug_patterns = [
                f"Attempting to verify OTP for {test_email}",
                f"Found",  # "Found X OTP(s) for..."
                "OTP(s) for",
                "verified:",
                "expires_at:"
            ]
            
            patterns_found = sum(1 for pattern in debug_patterns if pattern in logs)
            
            if patterns_found >= 3:
                self.log_test_result("otp_authentication", "Backend Debug Logs", True, 
                                   f"✅ Enhanced logging working - Found {patterns_found}/5 debug patterns")
                await self.cleanup_test_user_by_email(test_email)
                return True
            else:
                self.log_test_result("otp_authentication", "Backend Debug Logs", False, 
                                   f"Enhanced logging insufficient - Found {patterns_found}/5 debug patterns")
                await self.cleanup_test_user_by_email(test_email)
                return False
                
        except Exception as e:
            self.log_test_result("otp_authentication", "Backend Debug Logs", False, 
                               f"Error reading logs: {str(e)}")
            await self.cleanup_test_user_by_email(test_email)
            return False
    
    async def test_otp_resend_functionality(self):
        """Test OTP resend functionality"""
        timestamp = int(time.time())
        test_email = f"resend-{timestamp}@test.com"
        
        await self.cleanup_test_user_by_email(test_email)
        
        # Initial registration request
        success1, response1, status1 = await self.make_request(
            "POST", "/auth/register-request",
            {"email": test_email, "password": "TestPassword123"}
        )
        
        if not success1:
            self.log_test_result("otp_authentication", "OTP Resend", False, 
                               f"Initial registration failed: {status1}, {response1}")
            return False
        
        await asyncio.sleep(2)  # Wait to avoid cooldown
        
        # Test resend for registration
        success2, response2, status2 = await self.make_request(
            "POST", "/auth/resend-otp",
            {"email": test_email, "purpose": "registration"}
        )
        
        if success2 and response2.get("success"):
            # Verify new OTP works
            new_otp = await self.get_otp_from_database(test_email, "registration")
            if new_otp:
                success3, response3, status3 = await self.make_request(
                    "POST", "/auth/register-verify",
                    {"email": test_email, "otp": new_otp}
                )
                
                if success3:
                    self.log_test_result("otp_authentication", "OTP Resend", True, 
                                       "✅ OTP resend working - new OTP generated and verified")
                    await self.cleanup_test_user_by_email(test_email)
                    return True
                else:
                    self.log_test_result("otp_authentication", "OTP Resend", False, 
                                       f"New OTP verification failed: {status3}, {response3}")
                    await self.cleanup_test_user_by_email(test_email)
                    return False
            else:
                self.log_test_result("otp_authentication", "OTP Resend", False, 
                                   "Could not retrieve new OTP from database")
                await self.cleanup_test_user_by_email(test_email)
                return False
        else:
            self.log_test_result("otp_authentication", "OTP Resend", False, 
                               f"OTP resend failed: {status2}, {response2}")
            await self.cleanup_test_user_by_email(test_email)
            return False
    
    async def test_redis_rq_workers_production(self):
        """Test Redis and RQ Workers for production infrastructure"""
        # Test Redis connection
        try:
            import redis
            r = redis.Redis(host='localhost', port=6379, db=0)
            redis_ping = r.ping()
        except Exception as e:
            redis_ping = False
            redis_error = str(e)
        
        # Check RQ worker processes
        import subprocess
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            rq_workers = [line for line in result.stdout.split('\n') if 'rq worker' in line and 'python' in line]
            worker_count = len(rq_workers)
        except Exception as e:
            worker_count = 0
        
        if redis_ping and worker_count >= 4:
            self.log_test_result("otp_authentication", "Production Infrastructure", True, 
                               f"✅ Redis responding (PONG) and {worker_count} RQ workers running")
            return True
        else:
            error_msg = f"Redis: {'OK' if redis_ping else 'FAILED'}, Workers: {worker_count}/4"
            if not redis_ping:
                error_msg += f" (Redis error: {redis_error})"
            self.log_test_result("otp_authentication", "Production Infrastructure", False, error_msg)
            return False
    
    async def test_simple_login_still_works(self):
        """Test that simple login (no OTP) still works for existing users"""
        # Use existing OTP user if available, or create one
        if hasattr(self, 'otp_user_token') and hasattr(self, 'otp_test_email'):
            test_email = self.otp_test_email
            test_password = self.otp_test_password
        else:
            # Create a user via OTP flow first
            timestamp = int(time.time())
            test_email = f"simple-login-{timestamp}@test.com"
            test_password = "SimpleLogin123!"
            
            await self.cleanup_test_user_by_email(test_email)
            
            # Register via OTP
            await self.make_request(
                "POST", "/auth/register-request",
                {"email": test_email, "password": test_password}
            )
            
            await asyncio.sleep(1)
            
            otp = await self.get_otp_from_database(test_email, "registration")
            if otp:
                await self.make_request(
                    "POST", "/auth/register-verify",
                    {"email": test_email, "otp": otp}
                )
        
        # Now test simple login
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": test_email, "password": test_password}
        )
        
        if success and "access_token" in response:
            self.log_test_result("otp_authentication", "Simple Login Still Works", True, 
                               "✅ Simple email+password login working for existing users")
            if 'simple-login-' in test_email:
                await self.cleanup_test_user_by_email(test_email)
            return True
        else:
            self.log_test_result("otp_authentication", "Simple Login Still Works", False, 
                               f"Simple login failed: {status}, {response}")
            if 'simple-login-' in test_email:
                await self.cleanup_test_user_by_email(test_email)
            return False
    
    async def test_password_reset_flow_3_step(self):
        """Test 3-step password reset flow (forgot-password → verify-reset-otp → reset-password)"""
        timestamp = int(time.time())
        test_email = f"pwd-reset-{timestamp}@test.com"
        test_password = "PasswordReset123!"
        new_password = "NewPasswordReset123!"
        
        await self.cleanup_test_user_by_email(test_email)
        
        # First register user via OTP
        await self.make_request(
            "POST", "/auth/register-request",
            {"email": test_email, "password": test_password}
        )
        
        await asyncio.sleep(1)
        
        reg_otp = await self.get_otp_from_database(test_email, "registration")
        if reg_otp:
            await self.make_request(
                "POST", "/auth/register-verify",
                {"email": test_email, "otp": reg_otp}
            )
        
        await asyncio.sleep(2)
        
        # STEP 1: Request password reset
        success1, response1, status1 = await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": test_email}
        )
        
        if not success1:
            self.log_test_result("otp_authentication", "Password Reset 3-Step Flow", False, 
                               f"Step 1 failed: {status1}, {response1}")
            await self.cleanup_test_user_by_email(test_email)
            return False
        
        await asyncio.sleep(1)
        
        # STEP 2: Get OTP and verify it
        reset_otp = await self.get_otp_from_database(test_email, "password_reset")
        if not reset_otp:
            self.log_test_result("otp_authentication", "Password Reset 3-Step Flow", False, 
                               "Could not get password reset OTP")
            await self.cleanup_test_user_by_email(test_email)
            return False
        
        success2, response2, status2 = await self.make_request(
            "POST", "/auth/verify-reset-otp",
            {"email": test_email, "otp": reset_otp}
        )
        
        if not success2:
            self.log_test_result("otp_authentication", "Password Reset 3-Step Flow", False, 
                               f"Step 2 failed: {status2}, {response2}")
            await self.cleanup_test_user_by_email(test_email)
            return False
        
        # STEP 3: Reset password with verified OTP
        success3, response3, status3 = await self.make_request(
            "POST", "/auth/reset-password",
            {
                "email": test_email,
                "otp": reset_otp,
                "new_password": new_password
            }
        )
        
        if not success3:
            self.log_test_result("otp_authentication", "Password Reset 3-Step Flow", False, 
                               f"Step 3 failed: {status3}, {response3}")
            await self.cleanup_test_user_by_email(test_email)
            return False
        
        # STEP 4: Verify login with new password
        success4, response4, status4 = await self.make_request(
            "POST", "/auth/login",
            {"email": test_email, "password": new_password}
        )
        
        if success4 and "access_token" in response4:
            self.log_test_result("otp_authentication", "Password Reset 3-Step Flow", True, 
                               "✅ 3-step password reset flow working completely")
            await self.cleanup_test_user_by_email(test_email)
            return True
        else:
            self.log_test_result("otp_authentication", "Password Reset 3-Step Flow", False, 
                               f"Login with new password failed: {status4}, {response4}")
            await self.cleanup_test_user_by_email(test_email)
            return False

    # ==================== OTP AUTHENTICATION TESTS ====================
    
    async def setup_mongo_connection(self):
        """Setup MongoDB connection for OTP retrieval"""
        try:
            from motor.motor_asyncio import AsyncIOMotorClient
            import os
            
            mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
            self.mongo_client = AsyncIOMotorClient(mongo_url)
            return True
        except Exception as e:
            logger.error(f"Failed to setup MongoDB connection: {e}")
            return False
    
    async def get_otp_from_database(self, email: str, purpose: str) -> Optional[str]:
        """Get OTP from database for testing"""
        try:
            if not self.mongo_client:
                await self.setup_mongo_connection()
            
            db = self.mongo_client['outreach_hub']
            otp_doc = await db.otps.find_one({
                "email": email.lower(),
                "purpose": purpose,
                "verified": False
            })
            
            if otp_doc:
                return otp_doc["otp"]
            return None
        except Exception as e:
            logger.error(f"Error retrieving OTP from database: {e}")
            return None
    
    async def cleanup_test_otp_user(self):
        """Cleanup OTP test user"""
        try:
            if not self.mongo_client:
                await self.setup_mongo_connection()
            
            db = self.mongo_client['outreach_hub']
            # Delete user
            await db.users.delete_many({"email": self.otp_test_email})
            # Delete OTPs
            await db.otps.delete_many({"email": self.otp_test_email.lower()})
        except Exception as e:
            logger.error(f"Error cleaning up OTP test user: {e}")
    
    async def test_otp_registration_request(self):
        """Test OTP registration request - Step 1"""
        # Cleanup any existing test user
        await self.cleanup_test_otp_user()
        
        success, response, status = await self.make_request(
            "POST", "/auth/register-request",
            {"email": self.otp_test_email, "password": self.otp_test_password}
        )
        
        if success and response.get("success") and "OTP sent" in response.get("message", ""):
            self.log_test_result("otp_authentication", "OTP Registration Request", True)
            return True
        else:
            self.log_test_result("otp_authentication", "OTP Registration Request", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_otp_registration_verify(self):
        """Test OTP registration verification - Step 2"""
        # Get OTP from database
        otp = await self.get_otp_from_database(self.otp_test_email, "registration")
        
        if not otp:
            self.log_test_result("otp_authentication", "OTP Registration Verify", False, 
                               "Could not retrieve OTP from database")
            return False
        
        success, response, status = await self.make_request(
            "POST", "/auth/register-verify",
            {"email": self.otp_test_email, "otp": otp}
        )
        
        if success and "access_token" in response and "user" in response:
            # Store token for later tests
            self.otp_user_token = response["access_token"]
            self.otp_user_id = response["user"]["id"]
            self.log_test_result("otp_authentication", "OTP Registration Verify", True)
            return True
        else:
            self.log_test_result("otp_authentication", "OTP Registration Verify", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_forgot_password_request(self):
        """Test forgot password OTP request"""
        success, response, status = await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": self.otp_test_email}
        )
        
        if success and response.get("success") and "OTP sent" in response.get("message", ""):
            self.log_test_result("otp_authentication", "Forgot Password Request", True)
            return True
        else:
            self.log_test_result("otp_authentication", "Forgot Password Request", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_verify_reset_otp_separate(self):
        """Test verify reset OTP as separate endpoint"""
        # Request new OTP for this test
        await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": self.otp_test_email}
        )
        await asyncio.sleep(1)
        
        # Get OTP from database
        otp = await self.get_otp_from_database(self.otp_test_email, "password_reset")
        
        if not otp:
            self.log_test_result("otp_authentication", "Verify Reset OTP", False, 
                               "Could not retrieve password reset OTP from database")
            return False
        
        success, response, status = await self.make_request(
            "POST", "/auth/verify-reset-otp",
            {"email": self.otp_test_email, "otp": otp}
        )
        
        if success and response.get("success") and "verified successfully" in response.get("message", ""):
            self.log_test_result("otp_authentication", "Verify Reset OTP", True)
            return True
        else:
            self.log_test_result("otp_authentication", "Verify Reset OTP", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_reset_password_complete_flow(self):
        """Test complete password reset flow (request + reset)"""
        # Use a different email to avoid cooldown issues
        reset_test_email = "resettest@example.com"
        reset_test_password = "ResetTest123!"
        
        # First register this user
        await self.cleanup_test_user_by_email(reset_test_email)
        
        # Register user first
        reg_success, reg_response, reg_status = await self.make_request(
            "POST", "/auth/register-request",
            {"email": reset_test_email, "password": reset_test_password}
        )
        
        if reg_success:
            # Get registration OTP and complete registration
            reg_otp = await self.get_otp_from_database(reset_test_email, "registration")
            if reg_otp:
                await self.make_request(
                    "POST", "/auth/register-verify",
                    {"email": reset_test_email, "otp": reg_otp}
                )
        
        await asyncio.sleep(2)  # Wait to avoid cooldown
        
        # Now test password reset
        success, response, status = await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": reset_test_email}
        )
        
        if not success:
            self.log_test_result("otp_authentication", "Reset Password Complete Flow", False, 
                               f"Failed to request OTP: {status}, {response}")
            await self.cleanup_test_user_by_email(reset_test_email)
            return False
        
        await asyncio.sleep(2)  # Wait for OTP generation
        
        # Get OTP from database
        otp = await self.get_otp_from_database(reset_test_email, "password_reset")
        
        if not otp:
            self.log_test_result("otp_authentication", "Reset Password Complete Flow", False, 
                               "Could not get OTP for password reset")
            await self.cleanup_test_user_by_email(reset_test_email)
            return False
        
        # Reset password directly (without verify step to avoid OTP consumption)
        success, response, status = await self.make_request(
            "POST", "/auth/reset-password",
            {
                "email": reset_test_email,
                "otp": otp,
                "new_password": "NewResetTest123!"
            }
        )
        
        if success and response.get("success") and "reset successfully" in response.get("message", ""):
            self.log_test_result("otp_authentication", "Reset Password Complete Flow", True)
            
            # Test login with new password
            login_success, login_response, login_status = await self.make_request(
                "POST", "/auth/login",
                {"email": reset_test_email, "password": "NewResetTest123!"}
            )
            
            if login_success:
                self.log_test_result("otp_authentication", "Login After Password Reset", True)
            else:
                self.log_test_result("otp_authentication", "Login After Password Reset", False, 
                                   f"Login failed: {login_status}, {login_response}")
            
            await self.cleanup_test_user_by_email(reset_test_email)
            return True
        else:
            self.log_test_result("otp_authentication", "Reset Password Complete Flow", False, 
                               f"Status: {status}, Response: {response}")
            await self.cleanup_test_user_by_email(reset_test_email)
            return False
    
    async def test_login_with_new_password(self):
        """Test login with new password after reset"""
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": self.otp_test_email, "password": self.otp_new_password}
        )
        
        if success and "access_token" in response:
            self.log_test_result("otp_authentication", "Login with New Password", True)
            return True
        else:
            self.log_test_result("otp_authentication", "Login with New Password", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_otp_resend_registration(self):
        """Test OTP resend for registration"""
        # First create a new registration request
        test_email = "resendtest@example.com"
        await self.cleanup_test_user_by_email(test_email)
        
        # Initial registration request
        await self.make_request(
            "POST", "/auth/register-request",
            {"email": test_email, "password": "ResendTest123!"}
        )
        
        # Wait a moment then resend
        await asyncio.sleep(2)
        
        success, response, status = await self.make_request(
            "POST", "/auth/resend-otp",
            {"email": test_email, "purpose": "registration"}
        )
        
        if success and response.get("success") and "OTP sent" in response.get("message", ""):
            self.log_test_result("otp_authentication", "OTP Resend Registration", True)
            # Cleanup
            await self.cleanup_test_user_by_email(test_email)
            return True
        else:
            self.log_test_result("otp_authentication", "OTP Resend Registration", False, 
                               f"Status: {status}, Response: {response}")
            await self.cleanup_test_user_by_email(test_email)
            return False
    
    async def test_otp_resend_password_reset(self):
        """Test OTP resend for password reset"""
        # Use existing OTP user
        success, response, status = await self.make_request(
            "POST", "/auth/resend-otp",
            {"email": self.otp_test_email, "purpose": "password_reset"}
        )
        
        if success and response.get("success") and "OTP sent" in response.get("message", ""):
            self.log_test_result("otp_authentication", "OTP Resend Password Reset", True)
            return True
        else:
            self.log_test_result("otp_authentication", "OTP Resend Password Reset", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_invalid_otp(self):
        """Test invalid OTP handling"""
        success, response, status = await self.make_request(
            "POST", "/auth/register-verify",
            {"email": self.otp_test_email, "otp": "000000"}  # Invalid OTP
        )
        
        # Should fail with 400 status
        if not success and status == 400 and "Invalid or expired OTP" in str(response):
            self.log_test_result("otp_authentication", "Invalid OTP Handling", True)
            return True
        else:
            self.log_test_result("otp_authentication", "Invalid OTP Handling", False, 
                               f"Expected 400 error, got Status: {status}, Response: {response}")
            return False
    
    async def test_expired_otp_logic(self):
        """Test expired OTP logic by checking database expiration"""
        try:
            if not self.mongo_client:
                await self.setup_mongo_connection()
            
            db = self.mongo_client['outreach_hub']
            
            # Check if there are any OTPs with expiration logic
            otp_doc = await db.otps.find_one({})
            
            if otp_doc and "expires_at" in otp_doc:
                # Check that expires_at is a future datetime
                from datetime import datetime
                expires_at = otp_doc["expires_at"]
                created_at = otp_doc["created_at"]
                
                # Should expire 10 minutes after creation
                expected_expiry = created_at.timestamp() + (10 * 60)  # 10 minutes
                actual_expiry = expires_at.timestamp()
                
                # Allow 1 minute tolerance
                if abs(actual_expiry - expected_expiry) < 60:
                    self.log_test_result("otp_authentication", "OTP Expiration Logic", True, 
                                       "OTP expires 10 minutes after creation")
                    return True
                else:
                    self.log_test_result("otp_authentication", "OTP Expiration Logic", False, 
                                       f"Expiry time incorrect: expected ~{expected_expiry}, got {actual_expiry}")
                    return False
            else:
                self.log_test_result("otp_authentication", "OTP Expiration Logic", False, 
                                   "No OTP found in database to check expiration")
                return False
                
        except Exception as e:
            self.log_test_result("otp_authentication", "OTP Expiration Logic", False, 
                               f"Error checking expiration: {str(e)}")
            return False
    
    async def test_email_already_registered(self):
        """Test registration with already registered email"""
        success, response, status = await self.make_request(
            "POST", "/auth/register-request",
            {"email": self.otp_test_email, "password": "AnotherPassword123!"}
        )
        
        # Should fail with 400 status
        if not success and status == 400 and "already registered" in str(response):
            self.log_test_result("otp_authentication", "Email Already Registered", True)
            return True
        else:
            self.log_test_result("otp_authentication", "Email Already Registered", False, 
                               f"Expected 400 error, got Status: {status}, Response: {response}")
            return False
    
    async def test_nonexistent_email_password_reset(self):
        """Test password reset with non-existent email"""
        success, response, status = await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": "nonexistent@example.com"}
        )
        
        # Should succeed but not reveal if email exists (security)
        if success and response.get("success") and "If your email is registered" in response.get("message", ""):
            self.log_test_result("otp_authentication", "Non-existent Email Password Reset", True, 
                               "Security: doesn't reveal if email exists")
            return True
        else:
            self.log_test_result("otp_authentication", "Non-existent Email Password Reset", False, 
                               f"Status: {status}, Response: {response}")
            return False
    
    async def test_smtp_configuration(self):
        """Test SMTP configuration for OTP emails"""
        import os
        
        # Try to read from backend .env file
        try:
            with open('/app/backend/.env', 'r') as f:
                env_content = f.read()
                
            smtp_user = None
            smtp_host = None
            smtp_password = None
            
            for line in env_content.split('\n'):
                if line.startswith('SMTP_USER='):
                    smtp_user = line.split('=')[1].strip('"')
                elif line.startswith('SMTP_HOST='):
                    smtp_host = line.split('=')[1].strip('"')
                elif line.startswith('SMTP_PASSWORD='):
                    smtp_password = line.split('=')[1].strip('"')
            
            expected_user = "sashadhagle@gmail.com"
            expected_host = "smtp.gmail.com"
            
            if smtp_user == expected_user and smtp_host == expected_host and smtp_password:
                self.log_test_result("otp_authentication", "SMTP Configuration", True, 
                                   f"SMTP configured: {smtp_user} via {smtp_host}")
                return True
            else:
                self.log_test_result("otp_authentication", "SMTP Configuration", False, 
                                   f"SMTP config issue - User: {smtp_user}, Host: {smtp_host}, Password: {'Set' if smtp_password else 'Not set'}")
                return False
        except Exception as e:
            self.log_test_result("otp_authentication", "SMTP Configuration", False, 
                               f"Error reading SMTP config: {str(e)}")
            return False
    
    async def test_otp_password_reset_bug_fix(self):
        """Test the OTP password reset bug fix - 3-step flow should work now"""
        bug_fix_email = "bugfix@example.com"
        await self.cleanup_test_user_by_email(bug_fix_email)
        
        # Register user first
        await self.make_request(
            "POST", "/auth/register-request",
            {"email": bug_fix_email, "password": "BugFix123!"}
        )
        
        reg_otp = await self.get_otp_from_database(bug_fix_email, "registration")
        if reg_otp:
            await self.make_request(
                "POST", "/auth/register-verify",
                {"email": bug_fix_email, "otp": reg_otp}
            )
        
        await asyncio.sleep(2)
        
        # STEP 1: Request password reset
        forgot_success, forgot_response, forgot_status = await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": bug_fix_email}
        )
        
        if not forgot_success:
            self.log_test_result("otp_authentication", "OTP Password Reset Bug Fix - Step 1", False, 
                               f"Forgot password failed: {forgot_status}, {forgot_response}")
            await self.cleanup_test_user_by_email(bug_fix_email)
            return False
        
        await asyncio.sleep(1)
        
        # STEP 2: Get OTP from database
        otp = await self.get_otp_from_database(bug_fix_email, "password_reset")
        
        if not otp:
            self.log_test_result("otp_authentication", "OTP Password Reset Bug Fix - Step 2", False, 
                               "Could not get OTP from database")
            await self.cleanup_test_user_by_email(bug_fix_email)
            return False
        
        # STEP 3: Verify OTP (this marks it as verified=true)
        verify_success, verify_response, verify_status = await self.make_request(
            "POST", "/auth/verify-reset-otp",
            {"email": bug_fix_email, "otp": otp}
        )
        
        if not verify_success:
            self.log_test_result("otp_authentication", "OTP Password Reset Bug Fix - Step 3", False, 
                               f"OTP verification failed: {verify_status}, {verify_response}")
            await self.cleanup_test_user_by_email(bug_fix_email)
            return False
        
        # STEP 4: Reset password with verified OTP (THIS IS THE BUG FIX TEST)
        reset_success, reset_response, reset_status = await self.make_request(
            "POST", "/auth/reset-password",
            {
                "email": bug_fix_email,
                "otp": otp,
                "new_password": "NewBugFix123!"
            }
        )
        
        if not reset_success:
            self.log_test_result("otp_authentication", "OTP Password Reset Bug Fix - Step 4", False, 
                               f"Password reset failed after verification: {reset_status}, {reset_response}")
            await self.cleanup_test_user_by_email(bug_fix_email)
            return False
        
        # STEP 5: Verify password was actually changed by logging in with new password
        login_success, login_response, login_status = await self.make_request(
            "POST", "/auth/login",
            {"email": bug_fix_email, "password": "NewBugFix123!"}
        )
        
        if login_success and "access_token" in login_response:
            self.log_test_result("otp_authentication", "OTP Password Reset Bug Fix - Complete Flow", True, 
                               "✅ BUG FIX VERIFIED: 3-step password reset flow working (forgot → verify → reset → login)")
            await self.cleanup_test_user_by_email(bug_fix_email)
            return True
        else:
            self.log_test_result("otp_authentication", "OTP Password Reset Bug Fix - Step 5", False, 
                               f"Login with new password failed: {login_status}, {login_response}")
            await self.cleanup_test_user_by_email(bug_fix_email)
            return False

    async def cleanup_test_user_by_email(self, email: str):
        """Cleanup test user by email"""
        try:
            if not self.mongo_client:
                await self.setup_mongo_connection()
            
            db = self.mongo_client['outreach_hub']
            await db.users.delete_many({"email": email})
            await db.otps.delete_many({"email": email.lower()})
        except Exception as e:
            logger.error(f"Error cleaning up user {email}: {e}")

    # ==================== CREDITS AND PLANS TESTS ====================
    
    async def test_initial_credits(self):
        """Test that user gets 20 free credits on signup"""
        success, response, status = await self.make_request("GET", "/users/credits")
        
        if success and response.get("credits") == 20:
            self.log_test_result("credits_and_plans", "Initial Free Credits (20)", True)
            return True
        else:
            self.log_test_result("credits_and_plans", "Initial Free Credits (20)", False, f"Credits: {response.get('credits')}, Expected: 20")
            return False

    async def test_get_plans(self):
        """Test getting available plans"""
        success, response, status = await self.make_request("GET", "/plans")
        
        if success and isinstance(response, list) and len(response) > 0:
            # Check if Free plan exists
            free_plan = next((p for p in response if p.get("type") == "free"), None)
            if free_plan and free_plan.get("credits") == 20:
                self.log_test_result("credits_and_plans", "Get Available Plans", True)
                return True
            else:
                self.log_test_result("credits_and_plans", "Get Available Plans", False, "Free plan not found or incorrect credits")
                return False
        else:
            self.log_test_result("credits_and_plans", "Get Available Plans", False, f"Status: {status}, Response: {response}")
            return False

    # ==================== API KEY TESTS ====================
    
    async def test_create_api_key(self):
        """Test creating an API key"""
        success, response, status = await self.make_request(
            "POST", "/api-keys",
            {"name": "Test API Key"}
        )
        
        if success and "key" in response and response["key"].startswith("oh_"):
            self.api_key = response["key"]
            self.log_test_result("api_keys", "Create API Key", True)
            return True
        else:
            self.log_test_result("api_keys", "Create API Key", False, f"Status: {status}, Response: {response}")
            return False

    async def test_list_api_keys(self):
        """Test listing API keys"""
        success, response, status = await self.make_request("GET", "/api-keys")
        
        if success and isinstance(response, list) and len(response) > 0:
            # Check if our created API key is in the list
            found_key = any(key.get("key") == self.api_key for key in response)
            if found_key:
                self.log_test_result("api_keys", "List API Keys", True)
                return True
            else:
                self.log_test_result("api_keys", "List API Keys", False, "Created API key not found in list")
                return False
        else:
            self.log_test_result("api_keys", "List API Keys", False, f"Status: {status}, Response: {response}")
            return False

    async def test_api_key_authentication(self):
        """Test API key authentication on /api/v1/credits endpoint"""
        success, response, status = await self.make_request("GET", "/v1/credits", use_api_key=True)
        
        if success and "credits" in response and "user_id" in response:
            self.log_test_result("api_keys", "API Key Authentication", True)
            return True
        else:
            self.log_test_result("api_keys", "API Key Authentication", False, f"Status: {status}, Response: {response}")
            return False

    # ==================== CSV UPLOAD TESTS ====================
    
    async def test_csv_template_download(self):
        """Test CSV template download endpoint"""
        success, response, status = await self.make_request("GET", "/campaigns/download-template")
        
        if success and "template" in response:
            template = response["template"]
            expected_fields = ["FirstName", "LastName", "Email", "CompanyDomain", "LinkedInURL", "JobTitle", "Industry"]
            
            if "fields" in template and all(field in template["fields"] for field in expected_fields):
                self.log_test_result("csv_upload", "CSV Template Download", True)
                return True
            else:
                self.log_test_result("csv_upload", "CSV Template Download", False, f"Missing fields in template: {template.get('fields', [])}")
                return False
        else:
            self.log_test_result("csv_upload", "CSV Template Download", False, f"Status: {status}, Response: {response}")
            return False

    async def test_csv_upload_with_email_field(self):
        """Test CSV upload with email field"""
        # Create CSV content with email field
        csv_content = """FirstName,LastName,Email,CompanyDomain,LinkedInURL,JobTitle,Industry
Elad,Moshe,elad.moshe@microsoft.com,microsoft.com,https://www.linkedin.com/in/elad-moshe-05a90413/,Software Engineer,Technology
Jonathan,Myrvik,jonathan.myrvik@google.com,google.com,https://www.linkedin.com/in/jonathan-myrvik-3baa01109,Product Manager,Technology"""
        
        # Create multipart form data manually
        boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
        body = f"""------WebKitFormBoundary7MA4YWxkTrZu0gW\r
Content-Disposition: form-data; name="file"; filename="test_recipients.csv"\r
Content-Type: text/csv\r
\r
{csv_content}\r
------WebKitFormBoundary7MA4YWxkTrZu0gW--\r
"""
        
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}"
        }
        
        try:
            url = f"{self.api_url}/campaigns/upload-csv"
            request_headers = headers.copy()
            if self.auth_token:
                request_headers["Authorization"] = f"Bearer {self.auth_token}"
            
            async with self.session.post(url, data=body, headers=request_headers) as response:
                response_data = await response.json()
                success = response.status < 400
                
                if success and "recipients" in response_data:
                    recipients = response_data["recipients"]
                    # Check if email field is present
                    has_email = all("email" in r for r in recipients)
                    email_values = [r.get("email") for r in recipients]
                    
                    if has_email and "elad.moshe@microsoft.com" in email_values:
                        self.log_test_result("csv_upload", "CSV Upload with Email Field", True, f"Uploaded {len(recipients)} recipients with email addresses")
                        return True
                    else:
                        self.log_test_result("csv_upload", "CSV Upload with Email Field", False, f"Email field missing or incorrect: {email_values}")
                        return False
                else:
                    self.log_test_result("csv_upload", "CSV Upload with Email Field", False, f"Status: {response.status}, Response: {response_data}")
                    return False
                    
        except Exception as e:
            self.log_test_result("csv_upload", "CSV Upload with Email Field", False, f"Exception: {str(e)}")
            return False

    # ==================== EMAIL GENERATION TESTS ====================
    
    async def test_email_subject_body_separation(self):
        """Test that email generation returns separate subject and body"""
        if not self.campaign_id:
            self.log_test_result("email_generation", "Subject/Body Separation", False, "No campaign ID available")
            return False
        
        success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/recipients")
        
        if success and isinstance(response, list):
            recipients_with_separate_fields = []
            for recipient in response:
                if recipient.get("email_subject") and recipient.get("email_body"):
                    recipients_with_separate_fields.append(recipient)
            
            if len(recipients_with_separate_fields) > 0:
                # Check that subject and body are different
                sample_recipient = recipients_with_separate_fields[0]
                subject = sample_recipient.get("email_subject", "")
                body = sample_recipient.get("email_body", "")
                
                if subject != body and len(subject) < len(body):
                    self.log_test_result("email_generation", "Subject/Body Separation", True, 
                                       f"{len(recipients_with_separate_fields)} recipients have separate subject/body fields")
                    return True
                else:
                    self.log_test_result("email_generation", "Subject/Body Separation", False, 
                                       "Subject and body are not properly separated")
                    return False
            else:
                self.log_test_result("email_generation", "Subject/Body Separation", False, 
                                   "No recipients found with separate email_subject and email_body fields")
                return False
        else:
            self.log_test_result("email_generation", "Subject/Body Separation", False, f"Status: {status}, Response: {response}")
            return False

    async def test_brightdata_personalization(self):
        """Test that BrightData scraped data is used for personalization"""
        if not self.campaign_id:
            self.log_test_result("email_generation", "BrightData Personalization", False, "No campaign ID available")
            return False
        
        success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/recipients")
        
        if success and isinstance(response, list):
            personalized_emails = []
            for recipient in response:
                email_body = recipient.get("email_body", "")
                # Check if email contains personalized elements
                first_name = recipient.get("first_name", "")
                company_domain = recipient.get("company_domain", "")
                
                if first_name.lower() in email_body.lower() or company_domain.lower() in email_body.lower():
                    personalized_emails.append(recipient)
            
            if len(personalized_emails) > 0:
                self.log_test_result("email_generation", "BrightData Personalization", True, 
                                   f"{len(personalized_emails)} emails show personalization using recipient data")
                return True
            else:
                self.log_test_result("email_generation", "BrightData Personalization", False, 
                                   "No personalization detected in generated emails")
                return False
        else:
            self.log_test_result("email_generation", "BrightData Personalization", False, f"Status: {status}, Response: {response}")
            return False

    # ==================== GMAIL INTEGRATION TESTS ====================
    
    async def test_gmail_auth_url_generation(self):
        """Test Gmail OAuth URL generation"""
        success, response, status = await self.make_request("GET", "/gmail/auth-url")
        
        if success and "auth_url" in response and "state" in response:
            auth_url = response["auth_url"]
            if "accounts.google.com" in auth_url and "oauth2" in auth_url:
                self.log_test_result("gmail_integration", "Gmail Auth URL Generation", True)
                return True
            else:
                self.log_test_result("gmail_integration", "Gmail Auth URL Generation", False, f"Invalid auth URL: {auth_url}")
                return False
        else:
            self.log_test_result("gmail_integration", "Gmail Auth URL Generation", False, f"Status: {status}, Response: {response}")
            return False

    async def test_gmail_accounts_endpoint(self):
        """Test Gmail accounts endpoint (should return empty initially)"""
        success, response, status = await self.make_request("GET", "/gmail/accounts")
        
        if success and isinstance(response, list):
            self.log_test_result("gmail_integration", "Gmail Accounts Endpoint", True, f"Returned {len(response)} accounts")
            return True
        else:
            self.log_test_result("gmail_integration", "Gmail Accounts Endpoint", False, f"Status: {status}, Response: {response}")
            return False

    async def test_gmail_draft_creation_endpoint(self):
        """Test Gmail draft creation endpoint structure (without actual OAuth)"""
        if not self.campaign_id:
            self.log_test_result("gmail_integration", "Gmail Draft Creation Endpoint", False, "No campaign ID available")
            return False
        
        # Test with invalid account ID to check endpoint structure
        draft_request = {
            "account_id": "invalid-account-id",
            "recipient_ids": ["invalid-recipient-id"],
            "campaign_id": self.campaign_id
        }
        
        success, response, status = await self.make_request("POST", "/gmail/create-drafts", draft_request)
        
        # We expect this to fail with 404 (account not found), which means endpoint is working
        if status == 404 and "Gmail account not found" in str(response):
            self.log_test_result("gmail_integration", "Gmail Draft Creation Endpoint", True, "Endpoint structure is correct")
            return True
        else:
            self.log_test_result("gmail_integration", "Gmail Draft Creation Endpoint", False, f"Unexpected response - Status: {status}, Response: {response}")
            return False

    async def test_gmail_oauth_credentials(self):
        """Test that Gmail OAuth credentials are configured"""
        try:
            # Check if Gmail service can be imported and has credentials
            from services.gmail_service import GmailService
            
            if hasattr(GmailService, 'CLIENT_ID') and hasattr(GmailService, 'CLIENT_SECRET'):
                client_id = GmailService.CLIENT_ID
                client_secret = GmailService.CLIENT_SECRET
                
                if client_id and client_secret and len(client_id) > 20 and len(client_secret) > 20:
                    self.log_test_result("gmail_integration", "Gmail OAuth Credentials", True, "OAuth credentials are configured")
                    return True
                else:
                    self.log_test_result("gmail_integration", "Gmail OAuth Credentials", False, "OAuth credentials are incomplete")
                    return False
            else:
                self.log_test_result("gmail_integration", "Gmail OAuth Credentials", False, "OAuth credentials not found in GmailService")
                return False
                
        except Exception as e:
            self.log_test_result("gmail_integration", "Gmail OAuth Credentials", False, f"Error checking credentials: {str(e)}")
            return False

    # ==================== CAMPAIGN TESTS ====================
    
    async def test_create_campaign(self):
        """Test creating a campaign"""
        campaign_data = {
            "name": "Test Campaign",
            "sender_profile": {
                "company_url": "https://microsoft.com",
                "linkedin_url": "https://www.linkedin.com/company/microsoft",
                "text_input": "We are a leading technology company focused on innovation."
            },
            "tone": "professional",
            "intent": "introduction",
            "recipients": self.test_recipients
        }
        
        success, response, status = await self.make_request("POST", "/campaigns", campaign_data)
        
        if success and "id" in response:
            self.campaign_id = response["id"]
            self.log_test_result("campaigns", "Create Campaign", True)
            return True
        else:
            self.log_test_result("campaigns", "Create Campaign", False, f"Status: {status}, Response: {response}")
            return False

    async def test_get_campaigns(self):
        """Test getting user campaigns"""
        success, response, status = await self.make_request("GET", "/campaigns")
        
        if success and isinstance(response, list):
            # Check if our created campaign is in the list
            found_campaign = any(c.get("id") == self.campaign_id for c in response)
            if found_campaign:
                self.log_test_result("campaigns", "Get Campaigns", True)
                return True
            else:
                self.log_test_result("campaigns", "Get Campaigns", False, "Created campaign not found in list")
                return False
        else:
            self.log_test_result("campaigns", "Get Campaigns", False, f"Status: {status}, Response: {response}")
            return False

    async def test_campaign_progress(self):
        """Test getting campaign progress"""
        if not self.campaign_id:
            self.log_test_result("campaigns", "Campaign Progress", False, "No campaign ID available")
            return False
        
        success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/progress")
        
        if success and "campaign_id" in response and "status" in response:
            self.log_test_result("campaigns", "Campaign Progress", True)
            return True
        else:
            self.log_test_result("campaigns", "Campaign Progress", False, f"Status: {status}, Response: {response}")
            return False

    async def test_campaign_processing_completion(self):
        """Test waiting for campaign processing to complete"""
        if not self.campaign_id:
            self.log_test_result("campaigns", "Campaign Processing", False, "No campaign ID available")
            return False
        
        max_wait_time = 120  # 2 minutes
        check_interval = 10   # 10 seconds
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/progress")
            
            if success:
                campaign_status = response.get("status", "")
                logger.info(f"Campaign status: {campaign_status}, Progress: {response.get('progress', 0)}%")
                
                if campaign_status in ["completed", "failed"]:
                    if campaign_status == "completed":
                        self.log_test_result("campaigns", "Campaign Processing", True)
                        return True
                    else:
                        self.log_test_result("campaigns", "Campaign Processing", False, f"Campaign failed: {response}")
                        return False
            
            await asyncio.sleep(check_interval)
        
        self.log_test_result("campaigns", "Campaign Processing", False, "Timeout waiting for campaign completion")
        return False

    async def test_campaign_recipients_with_emails(self):
        """Test that recipients have email_draft field populated"""
        if not self.campaign_id:
            self.log_test_result("campaigns", "Email Generation", False, "No campaign ID available")
            return False
        
        success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/recipients")
        
        if success and isinstance(response, list):
            # Check if recipients have email_draft populated
            recipients_with_emails = [r for r in response if r.get("email_draft")]
            
            if len(recipients_with_emails) > 0:
                self.log_test_result("campaigns", "Email Generation", True, f"{len(recipients_with_emails)} emails generated")
                return True
            else:
                self.log_test_result("campaigns", "Email Generation", False, "No email drafts found in recipients")
                return False
        else:
            self.log_test_result("campaigns", "Email Generation", False, f"Status: {status}, Response: {response}")
            return False

    # ==================== ADMIN TESTS ====================
    
    async def test_admin_login(self):
        """Test admin login"""
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": self.admin_email, "password": self.admin_password}
        )
        
        if success and "access_token" in response:
            self.admin_token = response["access_token"]
            # Store current token temporarily
            temp_token = self.auth_token
            self.auth_token = self.admin_token
            
            # Verify admin role
            success_me, response_me, _ = await self.make_request("GET", "/auth/me")
            if success_me and response_me.get("role") == "admin":
                self.log_test_result("admin_endpoints", "Admin Login", True)
                # Restore regular user token
                self.auth_token = temp_token
                return True
            else:
                self.log_test_result("admin_endpoints", "Admin Login", False, "Admin role not verified")
                self.auth_token = temp_token
                return False
        else:
            self.log_test_result("admin_endpoints", "Admin Login", False, f"Status: {status}, Response: {response}")
            return False

    async def test_admin_enhanced_stats(self):
        """Test enhanced admin stats endpoint"""
        # Use admin token
        temp_token = self.auth_token
        self.auth_token = self.admin_token
        
        success, response, status = await self.make_request("GET", "/admin/stats")
        
        # Restore regular user token
        self.auth_token = temp_token
        
        if success and isinstance(response, dict):
            required_fields = [
                "total_users", "total_campaigns", "total_emails_generated", 
                "total_revenue", "active_campaigns", "total_credits_distributed"
            ]
            
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                self.log_test_result("admin_endpoints", "Enhanced Stats", True, f"All fields present: {list(response.keys())}")
                return True
            else:
                self.log_test_result("admin_endpoints", "Enhanced Stats", False, f"Missing fields: {missing_fields}")
                return False
        else:
            self.log_test_result("admin_endpoints", "Enhanced Stats", False, f"Status: {status}, Response: {response}")
            return False

    async def test_admin_user_credit_management(self):
        """Test admin user credit management endpoints"""
        if not self.user_id:
            self.log_test_result("admin_endpoints", "User Credit Management", False, "No regular user ID available")
            return False
        
        # Use admin token
        temp_token = self.auth_token
        self.auth_token = self.admin_token
        
        # Test 1: Add credits
        success, response, status = await self.make_request(
            "POST", f"/admin/users/{self.user_id}/add-credits?credits=50"
        )
        
        if not success:
            self.auth_token = temp_token
            self.log_test_result("admin_endpoints", "Add User Credits", False, f"Status: {status}, Response: {response}")
            return False
        
        add_credits_result = response.get("new_credits", 0)
        
        # Test 2: Deduct credits
        success, response, status = await self.make_request(
            "POST", f"/admin/users/{self.user_id}/deduct-credits?credits=10"
        )
        
        if not success:
            self.auth_token = temp_token
            self.log_test_result("admin_endpoints", "Deduct User Credits", False, f"Status: {status}, Response: {response}")
            return False
        
        deduct_credits_result = response.get("new_credits", 0)
        
        # Test 3: Update credits to specific amount
        success, response, status = await self.make_request(
            "PUT", f"/admin/users/{self.user_id}/credits?credits=100"
        )
        
        # Restore regular user token
        self.auth_token = temp_token
        
        if success and "success" in response:
            self.log_test_result("admin_endpoints", "User Credit Management", True, 
                               f"Add: {add_credits_result}, Deduct: {deduct_credits_result}, Update: Success")
            return True
        else:
            self.log_test_result("admin_endpoints", "User Credit Management", False, f"Update failed - Status: {status}, Response: {response}")
            return False

    async def test_admin_user_status_management(self):
        """Test admin user status management"""
        if not self.user_id:
            self.log_test_result("admin_endpoints", "User Status Management", False, "No regular user ID available")
            return False
        
        # Use admin token
        temp_token = self.auth_token
        self.auth_token = self.admin_token
        
        # Test 1: Disable user
        success, response, status = await self.make_request(
            "PUT", f"/admin/users/{self.user_id}/status?is_active=false"
        )
        
        if not success:
            self.auth_token = temp_token
            self.log_test_result("admin_endpoints", "User Status Management", False, f"Disable failed - Status: {status}, Response: {response}")
            return False
        
        # Test 2: Try to login with disabled user (should fail)
        self.auth_token = temp_token
        success_login, response_login, status_login = await self.make_request(
            "POST", "/auth/login",
            {"email": self.test_email, "password": self.test_password}
        )
        
        # Test 3: Re-enable user
        self.auth_token = self.admin_token
        success_enable, response_enable, status_enable = await self.make_request(
            "PUT", f"/admin/users/{self.user_id}/status?is_active=true"
        )
        
        # Restore regular user token
        self.auth_token = temp_token
        
        if success and success_enable and not success_login:
            self.log_test_result("admin_endpoints", "User Status Management", True, 
                               "User disabled, login blocked, then re-enabled successfully")
            return True
        else:
            self.log_test_result("admin_endpoints", "User Status Management", False, 
                               f"Disable: {success}, Login blocked: {not success_login}, Enable: {success_enable}")
            return False

    async def test_admin_transaction_history(self):
        """Test admin transaction history endpoint"""
        # Use admin token
        temp_token = self.auth_token
        self.auth_token = self.admin_token
        
        success, response, status = await self.make_request("GET", "/admin/transactions")
        
        # Restore regular user token
        self.auth_token = temp_token
        
        if success and isinstance(response, list):
            self.log_test_result("admin_endpoints", "Transaction History", True, f"Retrieved {len(response)} transactions")
            return True
        else:
            self.log_test_result("admin_endpoints", "Transaction History", False, f"Status: {status}, Response: {response}")
            return False

    async def test_admin_seo_settings(self):
        """Test admin SEO settings endpoints"""
        # Use admin token
        temp_token = self.auth_token
        self.auth_token = self.admin_token
        
        # Test 1: Get SEO settings
        success, response, status = await self.make_request("GET", "/admin/seo")
        
        if not success:
            self.auth_token = temp_token
            self.log_test_result("admin_endpoints", "SEO Settings", False, f"Get SEO failed - Status: {status}, Response: {response}")
            return False
        
        # Test 2: Update SEO settings
        seo_data = {
            "meta_title": "OutreachHub - Test Title",
            "meta_description": "Test description for OutreachHub platform",
            "meta_keywords": "email, outreach, automation, test",
            "og_image": "https://example.com/test-image.jpg"
        }
        
        success_update, response_update, status_update = await self.make_request(
            "PUT", "/admin/seo", seo_data
        )
        
        # Test 3: Verify update by getting settings again
        success_verify, response_verify, status_verify = await self.make_request("GET", "/admin/seo")
        
        # Restore regular user token
        self.auth_token = temp_token
        
        if success and success_update and success_verify:
            # Check if the updated data matches
            if response_verify.get("meta_title") == seo_data["meta_title"]:
                self.log_test_result("admin_endpoints", "SEO Settings", True, "Get, Update, and Verify successful")
                return True
            else:
                self.log_test_result("admin_endpoints", "SEO Settings", False, "Update verification failed")
                return False
        else:
            self.log_test_result("admin_endpoints", "SEO Settings", False, 
                               f"Get: {success}, Update: {success_update}, Verify: {success_verify}")
            return False

    async def test_admin_role_protection(self):
        """Test that admin endpoints require admin role"""
        # Use regular user token (should fail)
        success, response, status = await self.make_request("GET", "/admin/stats")
        
        if not success and status == 403:
            self.log_test_result("admin_endpoints", "Admin Role Protection", True, "Regular user correctly blocked from admin endpoints")
            return True
        else:
            self.log_test_result("admin_endpoints", "Admin Role Protection", False, 
                               f"Regular user not blocked - Status: {status}, Response: {response}")
            return False

    # ==================== INTEGRATION TESTS ====================
    
    async def test_redis_connection(self):
        """Test Redis connection"""
        try:
            import redis
            r = redis.Redis(host='localhost', port=6379, db=0)
            result = r.ping()
            if result:
                self.log_test_result("redis_worker", "Redis Connection", True)
                return True
            else:
                self.log_test_result("redis_worker", "Redis Connection", False, "Redis ping failed")
                return False
        except Exception as e:
            self.log_test_result("redis_worker", "Redis Connection", False, str(e))
            return False

    async def test_rq_worker_logs(self):
        """Test RQ worker logs"""
        try:
            # Check if RQ worker log file exists and has recent entries
            log_file = "/var/log/rq_worker.log"
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    logs = f.read()
                    if "Worker" in logs or "Job" in logs:
                        self.log_test_result("redis_worker", "RQ Worker Logs", True)
                        return True
                    else:
                        self.log_test_result("redis_worker", "RQ Worker Logs", False, "No worker activity in logs")
                        return False
            else:
                self.log_test_result("redis_worker", "RQ Worker Logs", False, "RQ worker log file not found")
                return False
        except Exception as e:
            self.log_test_result("redis_worker", "RQ Worker Logs", False, str(e))
            return False

    async def test_brightdata_integration(self):
        """Test BrightData integration (check if scraping is triggered)"""
        # This test checks if the BrightData API configuration is correct
        # We can't test the actual API call without triggering real scraping
        
        # Check if environment variables are set
        brightdata_key = os.environ.get('BRIGHTDATA_API_KEY')
        brightdata_dataset = os.environ.get('BRIGHTDATA_DATASET_ID')
        
        if brightdata_key and brightdata_dataset:
            # Check if the values match expected ones
            expected_key = "8aa3ee6f3f01143fdf1a48780a9be99bba44c3fbc029815ba9194b4e4fd0529c"
            expected_dataset = "gd_l1viktl72bvl7bjuj0"
            
            if brightdata_key == expected_key and brightdata_dataset == expected_dataset:
                self.log_test_result("integrations", "BrightData Configuration", True)
                return True
            else:
                self.log_test_result("integrations", "BrightData Configuration", False, "API key or dataset ID mismatch")
                return False
        else:
            self.log_test_result("integrations", "BrightData Configuration", False, "Environment variables not set")
            return False

    async def test_groq_integration(self):
        """Test Groq integration configuration"""
        # Check if Groq API key is configured
        groq_key = os.environ.get('GROQ_API_KEY')
        
        if groq_key:
            expected_key = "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"
            
            if groq_key == expected_key:
                self.log_test_result("integrations", "Groq Configuration", True)
                return True
            else:
                self.log_test_result("integrations", "Groq Configuration", False, "API key mismatch")
                return False
        else:
            self.log_test_result("integrations", "Groq Configuration", False, "Environment variable not set")
            return False

    # ==================== CLEANUP ====================
    
    async def cleanup_test_user(self):
        """Cleanup test user (for cleanup purposes)"""
        # This is a best-effort cleanup - we don't have a delete user endpoint
        # so we'll just revoke the API key if it exists
        if self.api_key:
            try:
                await self.make_request("DELETE", f"/api-keys/{self.api_key}")
            except:
                pass

    async def test_otp_flows_comprehensive(self):
        """Comprehensive test of all OTP flows as requested in review"""
        logger.info("🔥 STARTING COMPREHENSIVE OTP FLOWS TEST (PRIORITY: BUG FIX)")
        
        # Test 1: Registration Flow (2-step)
        reg_email = "user@test.com"
        await self.cleanup_test_user_by_email(reg_email)
        
        # Step 1: Registration request
        reg_req_success, reg_req_response, _ = await self.make_request(
            "POST", "/auth/register-request",
            {"email": reg_email, "password": "Test123!"}
        )
        
        if not reg_req_success:
            self.log_test_result("otp_authentication", "Registration Flow - Request", False, 
                               f"Registration request failed: {reg_req_response}")
            return False
        
        # Step 2: Get OTP and verify
        reg_otp = await self.get_otp_from_database(reg_email, "registration")
        if not reg_otp:
            self.log_test_result("otp_authentication", "Registration Flow - OTP Retrieval", False, 
                               "Could not retrieve registration OTP")
            return False
        
        # Step 3: Complete registration
        reg_verify_success, reg_verify_response, _ = await self.make_request(
            "POST", "/auth/register-verify",
            {"email": reg_email, "otp": reg_otp}
        )
        
        if not reg_verify_success or "access_token" not in reg_verify_response:
            self.log_test_result("otp_authentication", "Registration Flow - Verification", False, 
                               f"Registration verification failed: {reg_verify_response}")
            return False
        
        # Step 4: Verify user has 20 free credits
        user_token = reg_verify_response["access_token"]
        temp_token = self.auth_token
        self.auth_token = user_token
        
        credits_success, credits_response, _ = await self.make_request("GET", "/users/credits")
        self.auth_token = temp_token
        
        if not credits_success or credits_response.get("credits") != 20:
            self.log_test_result("otp_authentication", "Registration Flow - Free Credits", False, 
                               f"User doesn't have 20 free credits: {credits_response}")
            return False
        
        self.log_test_result("otp_authentication", "Registration Flow (2-step)", True, 
                           "✅ Complete registration flow working with 20 free credits")
        
        # Test 2: Forgot Password Flow (3-step) - THE CRITICAL BUG FIX
        logger.info("🔥 TESTING CRITICAL BUG FIX: 3-step password reset flow")
        
        # Step 1: Request password reset
        forgot_success, forgot_response, _ = await self.make_request(
            "POST", "/auth/forgot-password",
            {"email": reg_email}
        )
        
        if not forgot_success:
            self.log_test_result("otp_authentication", "Password Reset Flow - Request", False, 
                               f"Forgot password request failed: {forgot_response}")
            return False
        
        await asyncio.sleep(1)
        
        # Step 2: Get OTP from database
        reset_otp = await self.get_otp_from_database(reg_email, "password_reset")
        if not reset_otp:
            self.log_test_result("otp_authentication", "Password Reset Flow - OTP Retrieval", False, 
                               "Could not retrieve password reset OTP")
            return False
        
        # Step 3: Verify reset OTP (marks as verified=true)
        verify_success, verify_response, _ = await self.make_request(
            "POST", "/auth/verify-reset-otp",
            {"email": reg_email, "otp": reset_otp}
        )
        
        if not verify_success:
            self.log_test_result("otp_authentication", "Password Reset Flow - OTP Verification", False, 
                               f"OTP verification failed: {verify_response}")
            return False
        
        # Step 4: Reset password with verified OTP (THE BUG FIX)
        reset_success, reset_response, _ = await self.make_request(
            "POST", "/auth/reset-password",
            {
                "email": reg_email,
                "otp": reset_otp,
                "new_password": "NewTest123!"
            }
        )
        
        if not reset_success:
            self.log_test_result("otp_authentication", "Password Reset Flow - Password Reset", False, 
                               f"🚨 BUG NOT FIXED: Password reset failed after verification: {reset_response}")
            return False
        
        # Step 5: Verify password was changed by logging in
        login_success, login_response, _ = await self.make_request(
            "POST", "/auth/login",
            {"email": reg_email, "password": "NewTest123!"}
        )
        
        if not login_success or "access_token" not in login_response:
            self.log_test_result("otp_authentication", "Password Reset Flow - Login Verification", False, 
                               f"Login with new password failed: {login_response}")
            return False
        
        self.log_test_result("otp_authentication", "Password Reset Flow (3-step) - BUG FIX", True, 
                           "✅ CRITICAL BUG FIX VERIFIED: 3-step password reset flow working perfectly")
        
        # Test 3: Simple Login Flow
        login_simple_success, login_simple_response, _ = await self.make_request(
            "POST", "/auth/login",
            {"email": reg_email, "password": "NewTest123!"}
        )
        
        if login_simple_success and "access_token" in login_simple_response:
            self.log_test_result("otp_authentication", "Simple Login Flow", True, 
                               "✅ Simple login with email/password working")
        else:
            self.log_test_result("otp_authentication", "Simple Login Flow", False, 
                               f"Simple login failed: {login_simple_response}")
        
        # Cleanup
        await self.cleanup_test_user_by_email(reg_email)
        
        logger.info("🎉 COMPREHENSIVE OTP FLOWS TEST COMPLETED")
        return True

    # ==================== MAIN TEST RUNNER ====================
    
    async def test_first_trial_campaign_status(self):
        """Test the 'First trial' campaign status"""
        try:
            # Check database directly for "First trial" campaign (admin can see all)
            import os
            from motor.motor_asyncio import AsyncIOMotorClient
            
            mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
            client = AsyncIOMotorClient(mongo_url)
            db = client['outreach_hub']
            
            # Find "First trial" campaign
            first_trial_campaign = await db.campaigns.find_one({"name": "First trial"})
            
            if first_trial_campaign:
                campaign_status = first_trial_campaign.get("status", "")
                campaign_id = first_trial_campaign.get("id")
                
                if campaign_status == "completed":
                    # Check if recipients have generated emails
                    recipients = await db.recipients.find({"campaign_id": campaign_id}).to_list(100)
                    
                    if recipients:
                        recipients_with_emails = [r for r in recipients if r.get("email_subject") and r.get("email_body")]
                        
                        if len(recipients_with_emails) > 0:
                            self.log_test_result("campaigns", "First Trial Campaign Status", True, 
                                               f"Campaign completed with {len(recipients_with_emails)} generated emails")
                            client.close()
                            return True
                        else:
                            self.log_test_result("campaigns", "First Trial Campaign Status", False, 
                                               "Campaign completed but no generated emails found")
                            client.close()
                            return False
                    else:
                        self.log_test_result("campaigns", "First Trial Campaign Status", False, 
                                           "No recipients found for campaign")
                        client.close()
                        return False
                else:
                    self.log_test_result("campaigns", "First Trial Campaign Status", False, 
                                       f"Campaign status is '{campaign_status}', expected 'completed'")
                    client.close()
                    return False
            else:
                self.log_test_result("campaigns", "First Trial Campaign Status", False, 
                                   "First trial campaign not found in database")
                client.close()
                return False
                
        except Exception as e:
            self.log_test_result("campaigns", "First Trial Campaign Status", False, 
                               f"Error checking campaign: {str(e)}")
            return False

    async def test_rq_worker_status(self):
        """Test RQ worker status by checking supervisor logs"""
        try:
            import subprocess
            
            # Check if RQ worker process is running
            result = subprocess.run(['pgrep', '-f', 'rq worker'], capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout.strip():
                pid = result.stdout.strip().split('\n')[0]
                self.log_test_result("redis_worker", "RQ Worker Process", True, f"RQ worker running with PID {pid}")
                
                # Check supervisor logs for RQ worker
                try:
                    log_result = subprocess.run(['tail', '-n', '50', '/var/log/supervisor/rq_worker.out.log'], 
                                              capture_output=True, text=True)
                    if log_result.returncode == 0:
                        logs = log_result.stdout
                        if "Worker" in logs or "Job" in logs or "started" in logs:
                            self.log_test_result("redis_worker", "RQ Worker Logs", True, "Worker logs show activity")
                            return True
                        else:
                            self.log_test_result("redis_worker", "RQ Worker Logs", False, "No worker activity in logs")
                            return False
                    else:
                        self.log_test_result("redis_worker", "RQ Worker Logs", False, "Could not read worker logs")
                        return False
                except Exception as e:
                    self.log_test_result("redis_worker", "RQ Worker Logs", False, f"Error reading logs: {str(e)}")
                    return False
            else:
                self.log_test_result("redis_worker", "RQ Worker Process", False, "RQ worker process not found")
                return False
                
        except Exception as e:
            self.log_test_result("redis_worker", "RQ Worker Status", False, f"Error checking worker status: {str(e)}")
            return False

    async def test_redis_queue_status(self):
        """Test Redis queue status"""
        try:
            import redis
            from rq import Queue
            
            r = redis.Redis(host='localhost', port=6379, db=0)
            
            # Test Redis connection
            if not r.ping():
                self.log_test_result("redis_worker", "Redis Queue Status", False, "Redis connection failed")
                return False
            
            # Check queue status
            queue = Queue('default', connection=r)
            queue_length = len(queue)
            
            self.log_test_result("redis_worker", "Redis Queue Status", True, 
                               f"Redis connected, queue length: {queue_length}")
            return True
            
        except Exception as e:
            self.log_test_result("redis_worker", "Redis Queue Status", False, f"Error checking queue: {str(e)}")
            return False

    async def test_campaign_credit_deduction(self):
        """Test that credits are deducted during campaign processing"""
        if not self.campaign_id:
            self.log_test_result("campaigns", "Credit Deduction", False, "No campaign ID available")
            return False
        
        # Check campaign details to see if credits were used
        success, campaign_response, _ = await self.make_request("GET", f"/campaigns/{self.campaign_id}")
        if not success:
            self.log_test_result("campaigns", "Credit Deduction", False, "Could not get campaign details")
            return False
        
        credits_used = campaign_response.get("credits_used", 0)
        processed_recipients = campaign_response.get("processed_recipients", 0)
        
        if credits_used > 0 and processed_recipients > 0:
            # Also verify user credits were actually deducted
            success_credits, credits_response, _ = await self.make_request("GET", "/users/credits")
            if success_credits:
                current_credits = credits_response.get("credits", 0)
                # Admin may have used credits in previous campaigns, just verify deduction happened
                # We know credits_used > 0, so deduction is working
                
                self.log_test_result("campaigns", "Credit Deduction", True, 
                                   f"Credits correctly deducted: {credits_used} (user now has {current_credits} credits)")
                return True
            else:
                self.log_test_result("campaigns", "Credit Deduction", False, "Could not verify user credit balance")
                return False
        else:
            self.log_test_result("campaigns", "Credit Deduction", False, 
                               f"No credits used (credits_used: {credits_used}, processed: {processed_recipients})")
            return False

    async def run_otp_authentication_tests(self):
        """Run comprehensive OTP authentication tests"""
        logger.info("🔐 Starting OTP Authentication Tests")
        logger.info(f"Backend URL: {self.api_url}")
        
        await self.setup_session()
        
        try:
            # Setup MongoDB connection
            await self.setup_mongo_connection()
            
            # Test 1: SMTP Configuration
            logger.info("\n📧 Testing SMTP Configuration...")
            await self.test_smtp_configuration()
            
            # Test 2: Registration with OTP Flow
            logger.info("\n📝 Testing Registration with OTP Flow...")
            
            # Step 1: Registration Request
            await self.test_otp_registration_request()
            
            # Step 2: Registration Verify
            await self.test_otp_registration_verify()
            
            # Test 3: Forgot Password Flow
            logger.info("\n🔑 Testing Forgot Password Flow...")
            
            # Step 1: Forgot Password Request
            await self.test_forgot_password_request()
            
            # Step 2: Verify Reset OTP (separate test)
            await self.test_verify_reset_otp_separate()
            
            # Step 3: Reset Password (with fresh OTP)
            await self.test_reset_password_complete_flow()
            
            # Note: Login test is included in the reset password flow
            
            # Test 4: OTP Resend
            logger.info("\n🔄 Testing OTP Resend...")
            await self.test_otp_resend_registration()
            await self.test_otp_resend_password_reset()
            
            # Test 5: Edge Cases
            logger.info("\n⚠️ Testing Edge Cases...")
            await self.test_invalid_otp()
            await self.test_expired_otp_logic()
            await self.test_email_already_registered()
            await self.test_nonexistent_email_password_reset()
            
            # Test 6: OTP Verification Bug
            logger.info("\n🐛 Testing OTP Verification Bug...")
            await self.test_otp_verification_bug()
            
        finally:
            # Cleanup
            await self.cleanup_test_otp_user()
            if self.mongo_client:
                self.mongo_client.close()
            await self.cleanup_session()
        
        # Print summary
        self.print_test_summary()

    async def run_campaign_flow_tests(self):
        """Run the specific campaign flow tests requested in the review"""
        logger.info("🚀 Starting Campaign Flow Tests (Review Request)")
        logger.info(f"Backend URL: {self.api_url}")
        
        await self.setup_session()
        
        try:
            # Step 1: Login with admin credentials
            logger.info("\n🔐 Logging in with admin credentials...")
            success, response, status = await self.make_request(
                "POST", "/auth/login",
                {"email": self.admin_email, "password": self.admin_password}
            )
            
            if success and "access_token" in response:
                self.auth_token = response["access_token"]
                self.user_id = response["user"]["id"]
                logger.info("✅ Admin login successful")
            else:
                logger.error(f"❌ Admin login failed: {response}")
                return
            
            # Step 2: Redis and RQ Worker Status
            logger.info("\n🔄 Testing Redis and RQ Worker Status...")
            await self.test_redis_connection()
            await self.test_redis_queue_status()
            await self.test_rq_worker_status()
            
            # Step 3: Campaign Flow Test
            logger.info("\n📧 Testing Campaign Creation and Processing Flow...")
            
            # Create campaign with 1 recipient (with email address)
            campaign_data = {
                "name": "Review Test Campaign",
                "sender_profile": {
                    "company_url": "https://outreachhub.com",
                    "linkedin_url": "https://www.linkedin.com/company/outreachhub",
                    "text_input": "We are OutreachHub, a leading cold email automation platform."
                },
                "tone": "professional",
                "intent": "introduction",
                "recipients": [{
                    "first_name": "John",
                    "last_name": "Smith",
                    "email": "john.smith@example.com",
                    "company_domain": "example.com",
                    "linkedin_url": "https://www.linkedin.com/in/johnsmith/",
                    "job_title": "CEO",
                    "industry": "Technology"
                }]
            }
            
            success, response, status = await self.make_request("POST", "/campaigns", campaign_data)
            
            if success and "id" in response:
                self.campaign_id = response["id"]
                campaign_status = response.get("status", "")
                
                if campaign_status == "draft":
                    self.log_test_result("campaigns", "Campaign Creation (Draft Status)", True)
                    logger.info(f"✅ Campaign created with ID: {self.campaign_id}, Status: {campaign_status}")
                else:
                    self.log_test_result("campaigns", "Campaign Creation (Draft Status)", False, 
                                       f"Expected 'draft' status, got '{campaign_status}'")
            else:
                self.log_test_result("campaigns", "Campaign Creation", False, f"Status: {status}, Response: {response}")
                return
            
            # Step 4: Monitor campaign processing
            logger.info("\n⏳ Monitoring campaign processing (5-10 seconds expected)...")
            
            max_wait_time = 60  # 1 minute max
            check_interval = 5   # 5 seconds
            start_time = time.time()
            
            processing_started = False
            completed = False
            
            while time.time() - start_time < max_wait_time:
                success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/progress")
                
                if success:
                    campaign_status = response.get("status", "")
                    progress = response.get("progress", 0)
                    
                    logger.info(f"Campaign status: {campaign_status}, Progress: {progress}%")
                    
                    if campaign_status == "processing" and not processing_started:
                        processing_started = True
                        self.log_test_result("campaigns", "Campaign Status Change (Processing)", True)
                    
                    if campaign_status == "completed":
                        completed = True
                        self.log_test_result("campaigns", "Campaign Status Change (Completed)", True)
                        break
                    elif campaign_status == "failed":
                        self.log_test_result("campaigns", "Campaign Processing", False, f"Campaign failed: {response}")
                        break
                
                await asyncio.sleep(check_interval)
            
            if not completed:
                self.log_test_result("campaigns", "Campaign Processing", False, "Timeout waiting for completion")
                return
            
            # Step 5: Verify email generation
            logger.info("\n✉️ Verifying email generation...")
            success, recipients_response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/recipients")
            
            if success and isinstance(recipients_response, list) and len(recipients_response) > 0:
                recipient = recipients_response[0]
                
                # Check for email_subject and email_body
                if recipient.get("email_subject") and recipient.get("email_body"):
                    self.log_test_result("campaigns", "Email Subject/Body Generation", True, 
                                       f"Subject: '{recipient['email_subject'][:50]}...', Body length: {len(recipient['email_body'])}")
                else:
                    self.log_test_result("campaigns", "Email Subject/Body Generation", False, 
                                       "email_subject or email_body missing")
                
                # Check for BrightData scraping
                if recipient.get("scraped_data"):
                    self.log_test_result("campaigns", "BrightData Scraping", True, 
                                       "Scraped data found in recipient")
                else:
                    self.log_test_result("campaigns", "BrightData Scraping", False, 
                                       "No scraped data found")
            else:
                self.log_test_result("campaigns", "Email Generation", False, 
                                   f"No recipients found - Status: {status}, Response: {recipients_response}")
            
            # Step 6: Test credit deduction
            logger.info("\n💰 Testing credit deduction...")
            await self.test_campaign_credit_deduction()
            
            # Step 7: Gmail Integration Endpoints
            logger.info("\n📬 Testing Gmail Integration Endpoints...")
            await self.test_gmail_accounts_endpoint()
            await self.test_gmail_auth_url_generation()
            
            # Step 8: Check "First trial" campaign
            logger.info("\n🔍 Checking 'First trial' campaign status...")
            await self.test_first_trial_campaign_status()
            
        finally:
            await self.cleanup_session()
        
        # Print summary
        self.print_test_summary()

    async def run_otp_authentication_tests(self):
        """Run OTP authentication tests as requested in review"""
        logger.info("🔥 PRIORITY: OTP Authentication Testing (Bug Fix Focus)")
        logger.info(f"Backend URL: {self.api_url}")
        
        await self.setup_session()
        await self.setup_mongo_connection()
        
        try:
            # PRIORITY TEST: Comprehensive OTP Flows
            logger.info("\n🎯 TESTING COMPREHENSIVE OTP FLOWS...")
            await self.test_otp_flows_comprehensive()
            
            # Additional OTP Bug Fix Test
            logger.info("\n🔧 TESTING SPECIFIC BUG FIX...")
            await self.test_otp_password_reset_bug_fix()
            
            # Basic Authentication (for comparison)
            logger.info("\n📝 Testing Basic Authentication...")
            await self.test_user_registration()
            await self.test_user_login()
            await self.test_get_current_user()
            
        finally:
            await self.cleanup_session()
            if self.mongo_client:
                self.mongo_client.close()
        
        # Print summary
        self.print_test_summary()

    async def run_all_tests(self):
        """Run all backend tests with priority on OTP security fixes"""
        logger.info("🚀 CRITICAL OTP SECURITY FIX TESTING - OutreachHub Backend API Tests")
        logger.info(f"Backend URL: {self.api_url}")
        
        await self.setup_session()
        await self.setup_mongo_connection()
        
        try:
            # CRITICAL OTP SECURITY FIX TESTS - HIGHEST PRIORITY
            logger.info("\n🔥 CRITICAL OTP SECURITY FIX TESTING...")
            await self.test_legacy_register_endpoint_blocked()
            await self.test_otp_registration_flow_complete()
            await self.test_invalid_otp_scenarios()
            await self.test_backend_logs_debug_info()
            await self.test_otp_resend_functionality()
            await self.test_redis_rq_workers_production()
            await self.test_simple_login_still_works()
            await self.test_password_reset_flow_3_step()
            
            # Test 1: Authentication Flow
            logger.info("\n📝 Testing Authentication Flow...")
            await self.test_user_registration()
            await self.test_user_login()
            await self.test_get_current_user()
            
            # Test 2: Credits and Plans
            logger.info("\n💰 Testing Credits and Plans...")
            await self.test_initial_credits()
            await self.test_get_plans()
            
            # Test 3: API Key Management
            logger.info("\n🔑 Testing API Key Management...")
            await self.test_create_api_key()
            await self.test_list_api_keys()
            await self.test_api_key_authentication()
            
            # Test 4: CSV Upload with Email Field
            logger.info("\n📄 Testing CSV Upload with Email Field...")
            await self.test_csv_template_download()
            await self.test_csv_upload_with_email_field()
            
            # Test 5: Campaign Creation and Processing
            logger.info("\n📧 Testing Campaign Creation and Processing...")
            await self.test_create_campaign()
            await self.test_get_campaigns()
            await self.test_campaign_progress()
            
            # Wait for campaign processing
            logger.info("\n⏳ Waiting for campaign processing...")
            await self.test_campaign_processing_completion()
            await self.test_campaign_recipients_with_emails()
            
            # Test 6: Email Generation Enhancements
            logger.info("\n✉️ Testing Email Generation Enhancements...")
            await self.test_email_subject_body_separation()
            await self.test_brightdata_personalization()
            
            # Test 7: Gmail Integration
            logger.info("\n📬 Testing Gmail Integration...")
            await self.test_gmail_oauth_credentials()
            await self.test_gmail_auth_url_generation()
            await self.test_gmail_accounts_endpoint()
            await self.test_gmail_draft_creation_endpoint()
            
            # Test 8: Redis and Worker
            logger.info("\n🔄 Testing Redis and Worker...")
            await self.test_redis_connection()
            await self.test_rq_worker_logs()
            
            # Test 9: Integration Configuration
            logger.info("\n🔗 Testing Integration Configuration...")
            await self.test_brightdata_integration()
            await self.test_groq_integration()
            
            # Test 10: Admin Endpoints
            logger.info("\n👑 Testing Admin Endpoints...")
            await self.test_admin_login()
            await self.test_admin_enhanced_stats()
            await self.test_admin_user_credit_management()
            await self.test_admin_user_status_management()
            await self.test_admin_transaction_history()
            await self.test_admin_seo_settings()
            await self.test_admin_role_protection()
            
        finally:
            await self.cleanup_session()
            if self.mongo_client:
                self.mongo_client.close()
        
        # Print summary
        self.print_test_summary()

    def print_test_summary(self):
        """Print test summary"""
        logger.info("\n" + "="*60)
        logger.info("📊 TEST SUMMARY")
        logger.info("="*60)
        
        total_passed = 0
        total_failed = 0
        
        for category, results in self.test_results.items():
            passed = results["passed"]
            failed = results["failed"]
            total_passed += passed
            total_failed += failed
            
            status = "✅" if failed == 0 else "❌"
            logger.info(f"{status} {category.replace('_', ' ').title()}: {passed} passed, {failed} failed")
            
            # Show failed test details
            if failed > 0:
                for detail in results["details"]:
                    if not detail["success"]:
                        logger.error(f"   ❌ {detail['test']}: {detail['details']}")
        
        logger.info("-" * 60)
        logger.info(f"🎯 TOTAL: {total_passed} passed, {total_failed} failed")
        
        if total_failed == 0:
            logger.info("🎉 ALL TESTS PASSED!")
        else:
            logger.error(f"⚠️  {total_failed} TESTS FAILED")
        
        logger.info("="*60)


async def main():
    """Main test function"""
    tester = OutreachHubTester()
    
    # Run comprehensive tests including OTP authentication
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())