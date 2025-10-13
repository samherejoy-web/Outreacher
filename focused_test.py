#!/usr/bin/env python3
"""
Focused test for Gmail integration and enhanced email generation
"""

import asyncio
import aiohttp
import json
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FocusedTester:
    def __init__(self):
        self.base_url = "https://cold-outreach-gen.preview.emergentagent.com"
        self.api_url = f"{self.base_url}/api"
        self.session = None
        self.auth_token = None
        self.campaign_id = None
        
        # Test data with email addresses
        self.test_email = "test@example.com"
        self.test_password = "Test123!"
        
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

    async def setup_session(self):
        """Setup aiohttp session"""
        self.session = aiohttp.ClientSession()

    async def cleanup_session(self):
        """Cleanup aiohttp session"""
        if self.session:
            await self.session.close()

    async def make_request(self, method: str, endpoint: str, data: dict = None, headers: dict = None) -> tuple:
        """Make HTTP request and return (success, response_data, status_code)"""
        url = f"{self.api_url}{endpoint}"
        
        request_headers = {"Content-Type": "application/json"}
        if headers:
            request_headers.update(headers)
        
        if self.auth_token:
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

    async def login(self):
        """Login to get auth token"""
        success, response, status = await self.make_request(
            "POST", "/auth/login",
            {"email": self.test_email, "password": self.test_password}
        )
        
        if success and "access_token" in response:
            self.auth_token = response["access_token"]
            logger.info("✅ Login successful")
            return True
        else:
            logger.error(f"❌ Login failed: {response}")
            return False

    async def test_csv_template(self):
        """Test CSV template includes Email field"""
        logger.info("Testing CSV template...")
        success, response, status = await self.make_request("GET", "/campaigns/download-template")
        
        if success and "template" in response:
            fields = response["template"].get("fields", [])
            if "Email" in fields:
                logger.info("✅ CSV template includes Email field")
                return True
            else:
                logger.error(f"❌ Email field missing from template: {fields}")
                return False
        else:
            logger.error(f"❌ CSV template test failed: {response}")
            return False

    async def test_csv_upload(self):
        """Test CSV upload with email field"""
        logger.info("Testing CSV upload with email field...")
        
        csv_content = """FirstName,LastName,Email,CompanyDomain,LinkedInURL,JobTitle,Industry
Elad,Moshe,elad.moshe@microsoft.com,microsoft.com,https://www.linkedin.com/in/elad-moshe-05a90413/,Software Engineer,Technology
Jonathan,Myrvik,jonathan.myrvik@google.com,google.com,https://www.linkedin.com/in/jonathan-myrvik-3baa01109,Product Manager,Technology"""
        
        boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
        body = f"""------WebKitFormBoundary7MA4YWxkTrZu0gW\r
Content-Disposition: form-data; name="file"; filename="test_recipients.csv"\r
Content-Type: text/csv\r
\r
{csv_content}\r
------WebKitFormBoundary7MA4YWxkTrZu0gW--\r
"""
        
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": f"Bearer {self.auth_token}"
        }
        
        try:
            url = f"{self.api_url}/campaigns/upload-csv"
            async with self.session.post(url, data=body, headers=headers) as response:
                response_data = await response.json()
                
                if response.status < 400 and "recipients" in response_data:
                    recipients = response_data["recipients"]
                    has_emails = all("email" in r and r["email"] for r in recipients)
                    
                    if has_emails:
                        logger.info(f"✅ CSV upload successful with {len(recipients)} recipients with email addresses")
                        return True
                    else:
                        logger.error("❌ Recipients missing email addresses")
                        return False
                else:
                    logger.error(f"❌ CSV upload failed: {response_data}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ CSV upload exception: {e}")
            return False

    async def create_campaign(self):
        """Create campaign with email recipients"""
        logger.info("Creating campaign with email recipients...")
        
        campaign_data = {
            "name": "Gmail Integration Test Campaign",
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
            logger.info(f"✅ Campaign created: {self.campaign_id}")
            return True
        else:
            logger.error(f"❌ Campaign creation failed: {response}")
            return False

    async def wait_for_campaign_completion(self):
        """Wait for campaign processing to complete"""
        logger.info("Waiting for campaign processing...")
        
        max_wait_time = 120  # 2 minutes
        check_interval = 10   # 10 seconds
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/progress")
            
            if success:
                campaign_status = response.get("status", "")
                progress = response.get("progress", 0)
                logger.info(f"Campaign status: {campaign_status}, Progress: {progress}%")
                
                if campaign_status == "completed":
                    logger.info("✅ Campaign processing completed")
                    return True
                elif campaign_status == "failed":
                    logger.error(f"❌ Campaign processing failed: {response}")
                    return False
            
            await asyncio.sleep(check_interval)
        
        logger.error("❌ Campaign processing timeout")
        return False

    async def test_email_subject_body_separation(self):
        """Test that emails have separate subject and body fields"""
        logger.info("Testing email subject/body separation...")
        
        success, response, status = await self.make_request("GET", f"/campaigns/{self.campaign_id}/recipients")
        
        if success and isinstance(response, list):
            recipients_with_separate_fields = []
            for recipient in response:
                if recipient.get("email_subject") and recipient.get("email_body"):
                    recipients_with_separate_fields.append(recipient)
                    logger.info(f"Recipient {recipient.get('first_name')} - Subject: '{recipient.get('email_subject')[:50]}...'")
            
            if len(recipients_with_separate_fields) > 0:
                logger.info(f"✅ {len(recipients_with_separate_fields)} recipients have separate subject/body fields")
                return True
            else:
                logger.error("❌ No recipients found with separate email_subject and email_body fields")
                return False
        else:
            logger.error(f"❌ Failed to get recipients: {response}")
            return False

    async def test_gmail_auth_url(self):
        """Test Gmail OAuth URL generation"""
        logger.info("Testing Gmail OAuth URL generation...")
        
        success, response, status = await self.make_request("GET", "/gmail/auth-url")
        
        if success and "auth_url" in response and "state" in response:
            auth_url = response["auth_url"]
            if "accounts.google.com" in auth_url and "oauth2" in auth_url:
                logger.info("✅ Gmail OAuth URL generated successfully")
                logger.info(f"Auth URL: {auth_url[:100]}...")
                return True
            else:
                logger.error(f"❌ Invalid auth URL: {auth_url}")
                return False
        else:
            logger.error(f"❌ Gmail auth URL generation failed: {response}")
            return False

    async def test_gmail_accounts_endpoint(self):
        """Test Gmail accounts endpoint"""
        logger.info("Testing Gmail accounts endpoint...")
        
        success, response, status = await self.make_request("GET", "/gmail/accounts")
        
        if success and isinstance(response, list):
            logger.info(f"✅ Gmail accounts endpoint working (returned {len(response)} accounts)")
            return True
        else:
            logger.error(f"❌ Gmail accounts endpoint failed: {response}")
            return False

    async def test_gmail_draft_creation_structure(self):
        """Test Gmail draft creation endpoint structure"""
        logger.info("Testing Gmail draft creation endpoint structure...")
        
        draft_request = {
            "account_id": "invalid-account-id",
            "recipient_ids": ["invalid-recipient-id"],
            "campaign_id": self.campaign_id
        }
        
        success, response, status = await self.make_request("POST", "/gmail/create-drafts", draft_request)
        
        # We expect this to fail with 404 (account not found), which means endpoint is working
        if status == 404 and "Gmail account not found" in str(response):
            logger.info("✅ Gmail draft creation endpoint structure is correct")
            return True
        else:
            logger.error(f"❌ Unexpected response from draft creation endpoint - Status: {status}, Response: {response}")
            return False

    async def run_focused_tests(self):
        """Run focused tests for Gmail integration and email generation"""
        logger.info("🚀 Starting Focused Gmail Integration and Email Generation Tests")
        
        await self.setup_session()
        
        try:
            # Login
            if not await self.login():
                return
            
            # Test 1: CSV Template and Upload
            logger.info("\n📄 Testing CSV with Email Field...")
            await self.test_csv_template()
            await self.test_csv_upload()
            
            # Test 2: Campaign Creation and Processing
            logger.info("\n📧 Testing Campaign with Email Recipients...")
            if await self.create_campaign():
                if await self.wait_for_campaign_completion():
                    await self.test_email_subject_body_separation()
            
            # Test 3: Gmail Integration Endpoints
            logger.info("\n📬 Testing Gmail Integration...")
            await self.test_gmail_auth_url()
            await self.test_gmail_accounts_endpoint()
            await self.test_gmail_draft_creation_structure()
            
        finally:
            await self.cleanup_session()
        
        logger.info("\n✅ Focused testing completed!")

async def main():
    """Main test function"""
    tester = FocusedTester()
    await tester.run_focused_tests()

if __name__ == "__main__":
    asyncio.run(main())