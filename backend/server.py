from fastapi import FastAPI, APIRouter, Depends, HTTPException, Header, UploadFile, File, status
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, List
import logging
from pathlib import Path
import csv
import io

# Import config and database
from config import config
from database import db as database
from models import *
from services.auth_service import AuthService
from services.credit_service import CreditService
from services.payment_service import PaymentService
from services.api_key_service import APIKeyService
from services.job_service import JobService
from services.key_pool_service import KeyPoolService
from services.email_service import email_service
from services.otp_service import otp_service

# Create the main app
app = FastAPI(title="OutreachHub API", version="1.0.0")

# Create API router with /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Job service instance
job_service = JobService()

# ==================== DEPENDENCIES ====================

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Dependency to get current authenticated user"""
    token = credentials.credentials
    payload = AuthService.decode_token(token)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    
    user = await AuthService.get_user_by_id(database.get_db(), user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user

async def get_current_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require admin role"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

# ==================== AUTH ENDPOINTS ====================

# DEPRECATED: Legacy registration endpoint disabled - Use OTP-based registration instead
# Users must use /auth/register-request and /auth/register-verify for secure registration
# @api_router.post("/auth/register", response_model=Token, status_code=status.HTTP_201_CREATED)
# async def register(user_data: UserCreate):
#     """Register a new user - DEPRECATED: Use OTP-based registration"""
#     raise HTTPException(
#         status_code=410, 
#         detail="This registration endpoint is deprecated. Please use OTP-based registration via /auth/register-request"
#     )

@api_router.post("/auth/login", response_model=Token)
async def login(login_data: UserLogin):
    """Login user"""
    db_instance = database.get_db()
    
    user = await AuthService.authenticate_user(db_instance, login_data.email, login_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    # Create access token
    access_token = AuthService.create_access_token(data={"sub": user.id})
    
    return Token(
        access_token=access_token,
        user=UserResponse(**user.model_dump())
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user info"""
    return UserResponse(**current_user.model_dump())

@api_router.post("/auth/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user)
):
    """Change user password"""
    db_instance = database.get_db()
    
    # Verify current password
    user = await db_instance.users.find_one({"id": current_user.id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not AuthService.verify_password(password_data.current_password, user['password_hash']):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    # Validate new password
    if len(password_data.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters long")
    
    if password_data.new_password == password_data.current_password:
        raise HTTPException(status_code=400, detail="New password must be different from current password")
    
    # Hash new password
    new_password_hash = AuthService.hash_password(password_data.new_password)
    
    # Update password in database
    await db_instance.users.update_one(
        {"id": current_user.id},
        {"$set": {
            "password_hash": new_password_hash,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    logger.info(f"User {current_user.email} changed password successfully")
    
    return {"success": True, "message": "Password changed successfully"}

# ==================== OTP-BASED AUTH ENDPOINTS ====================

@api_router.post("/auth/register-request")
async def register_request(request_data: RegisterRequest):
    """Request registration with OTP - Step 1"""
    db_instance = database.get_db()
    
    # Check if user already exists
    existing_user = await AuthService.get_user_by_email(db_instance, request_data.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Validate password
    if len(request_data.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long")
    
    # Generate and store OTP with user data
    otp = await otp_service.create_otp(
        email=request_data.email,
        purpose="registration",
        user_data={
            "email": request_data.email,
            "password": request_data.password
        }
    )
    
    # Send OTP via email
    email_sent = email_service.send_otp_email(
        to_email=request_data.email,
        otp=otp,
        purpose="registration"
    )
    
    if not email_sent:
        raise HTTPException(status_code=500, detail="Failed to send OTP email. Please try again.")
    
    logger.info(f"Registration OTP sent to {request_data.email}")
    
    return {
        "success": True,
        "message": "OTP sent to your email. Please verify to complete registration.",
        "email": request_data.email
    }

@api_router.post("/auth/register-verify", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register_verify(verify_data: VerifyOTPRequest):
    """Verify OTP and complete registration - Step 2"""
    db_instance = database.get_db()
    
    logger.info(f"Registration verification attempt for {verify_data.email}")
    
    # Verify OTP
    is_valid, user_data = await otp_service.verify_otp(
        email=verify_data.email,
        otp=verify_data.otp,
        purpose="registration"
    )
    
    if not is_valid:
        logger.error(f"OTP verification failed for {verify_data.email}")
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    logger.info(f"OTP verified successfully for {verify_data.email}, proceeding to create user")
    
    # Check if user was created in the meantime
    existing_user = await AuthService.get_user_by_email(db_instance, verify_data.email)
    if existing_user:
        # Clean up OTP
        await otp_service.delete_otp(verify_data.email, "registration")
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user from stored data
    user_create = UserCreate(
        email=user_data["email"],
        password=user_data["password"]
    )
    user = await AuthService.create_user(db_instance, user_create)
    
    # Clean up OTP
    await otp_service.delete_otp(verify_data.email, "registration")
    
    # Create access token
    access_token = AuthService.create_access_token(data={"sub": user.id})
    
    logger.info(f"User {verify_data.email} registered successfully via OTP")
    
    return Token(
        access_token=access_token,
        user=UserResponse(**user.model_dump())
    )

@api_router.post("/auth/forgot-password")
async def forgot_password(request_data: ForgotPasswordRequest):
    """Request password reset with OTP"""
    db_instance = database.get_db()
    
    # Check if user exists
    user = await AuthService.get_user_by_email(db_instance, request_data.email)
    if not user:
        # Don't reveal if email exists or not for security
        return {
            "success": True,
            "message": "If your email is registered, you will receive an OTP shortly.",
            "email": request_data.email
        }
    
    # Generate and store OTP
    otp = await otp_service.create_otp(
        email=request_data.email,
        purpose="password_reset"
    )
    
    # Send OTP via email
    email_sent = email_service.send_otp_email(
        to_email=request_data.email,
        otp=otp,
        purpose="password_reset"
    )
    
    if not email_sent:
        raise HTTPException(status_code=500, detail="Failed to send OTP email. Please try again.")
    
    logger.info(f"Password reset OTP sent to {request_data.email}")
    
    return {
        "success": True,
        "message": "OTP sent to your email. Please check your inbox.",
        "email": request_data.email
    }

@api_router.post("/auth/verify-reset-otp")
async def verify_reset_otp(verify_data: VerifyOTPRequest):
    """Verify OTP for password reset"""
    # Verify OTP
    is_valid, _ = await otp_service.verify_otp(
        email=verify_data.email,
        otp=verify_data.otp,
        purpose="password_reset"
    )
    
    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    logger.info(f"Password reset OTP verified for {verify_data.email}")
    
    return {
        "success": True,
        "message": "OTP verified successfully. You can now reset your password."
    }

@api_router.post("/auth/reset-password")
async def reset_password(reset_data: ResetPasswordRequest):
    """Reset password with verified OTP"""
    db_instance = database.get_db()
    
    # Check if OTP is already verified (from verify-reset-otp step)
    is_valid, _ = await otp_service.check_verified_otp(
        email=reset_data.email,
        otp=reset_data.otp,
        purpose="password_reset"
    )
    
    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP. Please verify your OTP first.")
    
    # Check if user exists
    user = await AuthService.get_user_by_email(db_instance, reset_data.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Validate new password
    if len(reset_data.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long")
    
    # Hash new password
    new_password_hash = AuthService.hash_password(reset_data.new_password)
    
    # Update password in database
    await db_instance.users.update_one(
        {"id": user.id},
        {"$set": {
            "password_hash": new_password_hash,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Clean up OTP
    await otp_service.delete_otp(reset_data.email, "password_reset")
    
    logger.info(f"Password reset successfully for {reset_data.email}")
    
    return {
        "success": True,
        "message": "Password reset successfully. You can now login with your new password."
    }

@api_router.post("/auth/resend-otp")
async def resend_otp(request_data: dict):
    """Resend OTP for registration or password reset"""
    email = request_data.get("email")
    purpose = request_data.get("purpose", "registration")  # registration or password_reset
    
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    
    if purpose not in ["registration", "password_reset"]:
        raise HTTPException(status_code=400, detail="Invalid purpose")
    
    # For registration, get the stored user data
    if purpose == "registration":
        # Find existing OTP record to get user data
        otp_doc = await database.get_db().otps.find_one({
            "email": email.lower(),
            "purpose": purpose
        })
        
        if not otp_doc:
            raise HTTPException(status_code=400, detail="No pending registration found. Please start registration again.")
        
        user_data = otp_doc.get("user_data", {})
    else:
        user_data = None
    
    # Generate new OTP
    otp = await otp_service.create_otp(
        email=email,
        purpose=purpose,
        user_data=user_data
    )
    
    # Send OTP via email
    email_sent = email_service.send_otp_email(
        to_email=email,
        otp=otp,
        purpose=purpose
    )
    
    if not email_sent:
        raise HTTPException(status_code=500, detail="Failed to send OTP email. Please try again.")
    
    logger.info(f"OTP resent to {email} (purpose: {purpose})")
    
    return {
        "success": True,
        "message": "OTP sent to your email."
    }

# ==================== USER ENDPOINTS ====================

@api_router.get("/users/credits", response_model=dict)
async def get_credits(current_user: User = Depends(get_current_user)):
    """Get user's credit balance"""
    db_instance = database.get_db()
    credits = await CreditService.get_user_credits(db_instance, current_user.id)
    return {"credits": credits}

# ==================== PLANS ENDPOINTS ====================

@api_router.get("/plans", response_model=List[Plan])
async def get_plans():
    """Get all available plans"""
    db_instance = database.get_db()
    plans = await db_instance.plans.find({"is_active": True}, {"_id": 0}).to_list(100)
    return plans

@api_router.post("/plans", response_model=Plan)
async def create_plan(plan: Plan, current_user: User = Depends(get_current_admin_user)):
    """Create a new plan (Admin only)"""
    db_instance = database.get_db()
    
    plan_dict = plan.model_dump()
    plan_dict['created_at'] = plan_dict['created_at'].isoformat()
    
    await db_instance.plans.insert_one(plan_dict)
    return plan

# ==================== PAYMENT ENDPOINTS ====================

@api_router.post("/payments/create-order", response_model=dict)
async def create_payment_order(
    plan_id: str,
    current_user: User = Depends(get_current_user)
):
    """Create a payment order"""
    db_instance = database.get_db()
    
    # Get plan
    plan = await db_instance.plans.find_one({"id": plan_id})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # Create transaction
    transaction = await PaymentService.create_transaction(
        db_instance,
        current_user.id,
        plan_id,
        plan['price'],
        plan['credits']
    )
    
    # Create PayPal order (simplified)
    paypal_order = PaymentService.create_paypal_order(plan['price'], plan['name'])
    
    return {
        "transaction_id": transaction.id,
        "paypal_order_id": paypal_order['id'],
        "amount": plan['price'],
        "credits": plan['credits']
    }

@api_router.post("/payments/capture-order", response_model=dict)
async def capture_payment_order(
    transaction_id: str,
    paypal_order_id: str,
    current_user: User = Depends(get_current_user)
):
    """Capture a payment order"""
    db_instance = database.get_db()
    
    # Complete transaction
    success = await PaymentService.complete_transaction(db_instance, transaction_id, paypal_order_id)
    
    if not success:
        raise HTTPException(status_code=400, detail="Failed to complete transaction")
    
    return {"success": True, "message": "Payment completed successfully"}

@api_router.get("/payments/history", response_model=List[Transaction])
async def get_payment_history(current_user: User = Depends(get_current_user)):
    """Get user's payment history"""
    db_instance = database.get_db()
    transactions = await PaymentService.get_user_transactions(db_instance, current_user.id)
    return transactions

# ==================== CAMPAIGN ENDPOINTS ====================

@api_router.post("/campaigns", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    campaign_data: CampaignCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new campaign"""
    db_instance = database.get_db()
    
    # Check if user has sufficient credits
    required_credits = len(campaign_data.recipients)
    has_credits = await CreditService.has_sufficient_credits(db_instance, current_user.id, required_credits)
    
    if not has_credits:
        raise HTTPException(status_code=400, detail="Insufficient credits")
    
    # Create campaign
    campaign = Campaign(
        user_id=current_user.id,
        name=campaign_data.name,
        sender_profile=campaign_data.sender_profile,
        tone=campaign_data.tone,
        intent=campaign_data.intent,
        total_recipients=len(campaign_data.recipients)
    )
    
    campaign_dict = campaign.model_dump()
    campaign_dict['created_at'] = campaign_dict['created_at'].isoformat()
    campaign_dict['updated_at'] = campaign_dict['updated_at'].isoformat()
    
    await db_instance.campaigns.insert_one(campaign_dict)
    
    # Create recipients
    for recipient_data in campaign_data.recipients:
        recipient = Recipient(
            campaign_id=campaign.id,
            **recipient_data.model_dump()
        )
        
        recipient_dict = recipient.model_dump()
        recipient_dict['created_at'] = recipient_dict['created_at'].isoformat()
        
        await db_instance.recipients.insert_one(recipient_dict)
    
    # Create job
    job = await job_service.create_job(db_instance, campaign.id, len(campaign_data.recipients))
    
    # Update campaign with job_id
    await db_instance.campaigns.update_one(
        {"id": campaign.id},
        {"$set": {"job_id": job.id}}
    )
    
    # Enqueue campaign processing
    job_service.enqueue_campaign_processing(campaign.id, config.DB_NAME)
    
    return CampaignResponse(**campaign.model_dump())

@api_router.get("/campaigns", response_model=List[CampaignResponse])
async def get_campaigns(current_user: User = Depends(get_current_user)):
    """Get user's campaigns"""
    db_instance = database.get_db()
    campaigns = await db_instance.campaigns.find(
        {"user_id": current_user.id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Convert datetime strings
    for campaign in campaigns:
        if isinstance(campaign.get('created_at'), str):
            campaign['created_at'] = datetime.fromisoformat(campaign['created_at'])
        if isinstance(campaign.get('updated_at'), str):
            campaign['updated_at'] = datetime.fromisoformat(campaign['updated_at'])
    
    return campaigns

@api_router.get("/campaigns/download-template", response_model=dict)
async def download_csv_template():
    """Get CSV template structure"""
    return {
        "template": {
            "fields": ["FirstName", "LastName", "Email", "CompanyDomain", "LinkedInURL", "JobTitle", "Industry"],
            "example": {
                "FirstName": "John",
                "LastName": "Doe",
                "Email": "john.doe@example.com",
                "CompanyDomain": "example.com",
                "LinkedInURL": "https://www.linkedin.com/in/johndoe/",
                "JobTitle": "CEO",
                "Industry": "Technology"
            }
        }
    }

@api_router.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(campaign_id: str, current_user: User = Depends(get_current_user)):
    """Get campaign details"""
    db_instance = database.get_db()
    campaign = await db_instance.campaigns.find_one(
        {"id": campaign_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    if isinstance(campaign.get('created_at'), str):
        campaign['created_at'] = datetime.fromisoformat(campaign['created_at'])
    if isinstance(campaign.get('updated_at'), str):
        campaign['updated_at'] = datetime.fromisoformat(campaign['updated_at'])
    
    return campaign

@api_router.get("/campaigns/{campaign_id}/recipients", response_model=List[Recipient])
async def get_campaign_recipients(campaign_id: str, current_user: User = Depends(get_current_user)):
    """Get campaign recipients"""
    db_instance = database.get_db()
    
    # Verify campaign ownership
    campaign = await db_instance.campaigns.find_one({"id": campaign_id, "user_id": current_user.id})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    recipients = await db_instance.recipients.find({"campaign_id": campaign_id}, {"_id": 0}).to_list(1000)
    
    for recipient in recipients:
        if isinstance(recipient.get('created_at'), str):
            recipient['created_at'] = datetime.fromisoformat(recipient['created_at'])
    
    return recipients

@api_router.get("/campaigns/{campaign_id}/progress", response_model=dict)
async def get_campaign_progress(campaign_id: str, current_user: User = Depends(get_current_user)):
    """Get campaign processing progress"""
    db_instance = database.get_db()
    
    # Verify campaign ownership
    campaign = await db_instance.campaigns.find_one({"id": campaign_id, "user_id": current_user.id})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Get job status
    job_status = None
    if campaign.get('job_id'):
        job_status = await job_service.get_job_status(db_instance, campaign['job_id'])
    
    return {
        "campaign_id": campaign_id,
        "status": campaign['status'],
        "total_recipients": campaign['total_recipients'],
        "processed_recipients": campaign['processed_recipients'],
        "progress": job_status['progress'] if job_status else 0,
        "estimated_completion": job_status.get('estimated_completion') if job_status else None
    }

@api_router.post("/campaigns/upload-csv", response_model=dict)
async def upload_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Upload CSV file with recipients"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")
    
    try:
        contents = await file.read()
        csv_data = io.StringIO(contents.decode('utf-8'))
        reader = csv.DictReader(csv_data)
        
        recipients = []
        for row in reader:
            recipients.append({
                "first_name": row.get('FirstName', ''),
                "last_name": row.get('LastName', ''),
                "email": row.get('Email', ''),
                "company_domain": row.get('CompanyDomain', ''),
                "linkedin_url": row.get('LinkedInURL', ''),
                "job_title": row.get('JobTitle', ''),
                "industry": row.get('Industry', '')
            })
        
        return {
            "success": True,
            "recipients_count": len(recipients),
            "recipients": recipients
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error parsing CSV: {str(e)}")

# ==================== API KEY ENDPOINTS ====================

@api_router.post("/api-keys", response_model=APIKey)
async def create_api_key(
    api_key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new API key"""
    db_instance = database.get_db()
    api_key = await APIKeyService.create_api_key(db_instance, current_user.id, api_key_data.name)
    return api_key

@api_router.get("/api-keys", response_model=List[APIKey])
async def get_api_keys(current_user: User = Depends(get_current_user)):
    """Get user's API keys"""
    db_instance = database.get_db()
    keys = await APIKeyService.get_user_api_keys(db_instance, current_user.id)
    return keys

@api_router.delete("/api-keys/{key}", response_model=dict)
async def revoke_api_key(key: str, current_user: User = Depends(get_current_user)):
    """Revoke an API key"""
    db_instance = database.get_db()
    success = await APIKeyService.revoke_api_key(db_instance, key, current_user.id)
    
    if not success:
        raise HTTPException(status_code=404, detail="API key not found")
    
    return {"success": True, "message": "API key revoked"}


# ==================== GMAIL INTEGRATION ENDPOINTS ====================

from services.gmail_service import GmailService

@api_router.get("/gmail/auth-url", response_model=dict)
async def get_gmail_auth_url(current_user: User = Depends(get_current_user)):
    """Get Gmail OAuth authorization URL"""
    try:
        # Redirect URI should be the backend callback endpoint
        redirect_uri = f"{config.CORS_ORIGINS[0]}/api/gmail/callback" if config.CORS_ORIGINS[0] != '*' else "http://localhost:8001/api/gmail/callback"
        
        # Use user ID as state for security
        state = current_user.id
        
        auth_url = GmailService.get_auth_url(state, redirect_uri)
        
        return {
            "auth_url": auth_url,
            "state": state
        }
    except Exception as e:
        logger.error(f"Error generating Gmail auth URL: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate authorization URL")

@api_router.get("/gmail/callback")
async def gmail_oauth_callback(
    code: str,
    state: str
):
    """Handle Gmail OAuth callback and return success page"""
    try:
        db_instance = database.get_db()
        
        # Verify user exists
        user = await db_instance.users.find_one({"id": state})
        if not user:
            # Return error HTML
            html_content = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Gmail Connection Failed</title>
                <style>
                    body { font-family: Arial, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
                    .container { background: white; padding: 40px; border-radius: 10px; box-shadow: 0 10px 40px rgba(0,0,0,0.3); text-align: center; }
                    .error { color: #ef4444; font-size: 24px; margin-bottom: 20px; }
                    .message { color: #6b7280; margin-bottom: 30px; }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="error">❌ Connection Failed</div>
                    <div class="message">Invalid authentication state. Please try again.</div>
                    <script>setTimeout(() => window.close(), 3000);</script>
                </div>
            </body>
            </html>
            """
            return HTMLResponse(content=html_content, status_code=400)
        
        # Exchange code for tokens
        redirect_uri = f"{config.CORS_ORIGINS[0]}/api/gmail/callback" if config.CORS_ORIGINS[0] != '*' else "http://localhost:8001/api/gmail/callback"
        
        token_data = await GmailService.exchange_code_for_tokens(code, redirect_uri)
        
        # Check if account already exists
        existing_account = await db_instance.gmail_accounts.find_one({
            "user_id": state,
            "email": token_data['email']
        })
        
        if existing_account:
            # Update existing account
            await db_instance.gmail_accounts.update_one(
                {"id": existing_account['id']},
                {
                    "$set": {
                        "access_token": token_data['access_token'],
                        "refresh_token": token_data['refresh_token'],
                        "token_expiry": token_data['token_expiry'],
                        "is_active": True,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
        else:
            # Create new account
            from models import GmailAccount
            gmail_account = GmailAccount(
                user_id=state,
                email=token_data['email'],
                access_token=token_data['access_token'],
                refresh_token=token_data['refresh_token'],
                token_expiry=datetime.fromisoformat(token_data['token_expiry']) if token_data['token_expiry'] else datetime.now(timezone.utc)
            )
            
            account_dict = gmail_account.model_dump()
            account_dict['created_at'] = account_dict['created_at'].isoformat()
            account_dict['updated_at'] = account_dict['updated_at'].isoformat()
            account_dict['token_expiry'] = account_dict['token_expiry'].isoformat()
            
            await db_instance.gmail_accounts.insert_one(account_dict)
        
        # Return success HTML that closes the popup
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Gmail Connected Successfully</title>
            <style>
                body {{ font-family: Arial, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }}
                .container {{ background: white; padding: 40px; border-radius: 10px; box-shadow: 0 10px 40px rgba(0,0,0,0.3); text-align: center; max-width: 400px; }}
                .success {{ color: #10b981; font-size: 48px; margin-bottom: 20px; }}
                .title {{ color: #1f2937; font-size: 24px; font-weight: bold; margin-bottom: 10px; }}
                .email {{ color: #6b7280; font-size: 16px; margin-bottom: 20px; padding: 10px; background: #f3f4f6; border-radius: 5px; }}
                .message {{ color: #6b7280; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success">✓</div>
                <div class="title">Gmail Account Connected!</div>
                <div class="email">{token_data['email']}</div>
                <div class="message">This window will close automatically...</div>
                <script>
                    // Notify parent window and close popup
                    if (window.opener) {{
                        window.opener.postMessage({{ type: 'gmail-connected', email: '{token_data['email']}' }}, '*');
                    }}
                    setTimeout(() => window.close(), 2000);
                </script>
            </div>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        logger.error(f"Error in Gmail OAuth callback: {e}")
        # Return error HTML
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Gmail Connection Failed</title>
            <style>
                body {{ font-family: Arial, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }}
                .container {{ background: white; padding: 40px; border-radius: 10px; box-shadow: 0 10px 40px rgba(0,0,0,0.3); text-align: center; max-width: 400px; }}
                .error {{ color: #ef4444; font-size: 48px; margin-bottom: 20px; }}
                .title {{ color: #1f2937; font-size: 24px; font-weight: bold; margin-bottom: 10px; }}
                .message {{ color: #6b7280; font-size: 14px; margin-bottom: 20px; }}
                .details {{ color: #9ca3af; font-size: 12px; padding: 10px; background: #f3f4f6; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="error">✗</div>
                <div class="title">Connection Failed</div>
                <div class="message">Failed to connect Gmail account</div>
                <div class="details">{str(e)}</div>
                <script>setTimeout(() => window.close(), 5000);</script>
            </div>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=500)

@api_router.get("/gmail/accounts", response_model=List[GmailAccountResponse])
async def get_gmail_accounts(current_user: User = Depends(get_current_user)):
    """Get user's connected Gmail accounts"""
    db_instance = database.get_db()
    
    accounts = await db_instance.gmail_accounts.find(
        {"user_id": current_user.id, "is_active": True},
        {"_id": 0, "access_token": 0, "refresh_token": 0}
    ).to_list(100)
    
    for account in accounts:
        if isinstance(account.get('created_at'), str):
            account['created_at'] = datetime.fromisoformat(account['created_at'])
    
    return [GmailAccountResponse(**account) for account in accounts]

@api_router.delete("/gmail/accounts/{account_id}", response_model=dict)
async def disconnect_gmail_account(
    account_id: str,
    current_user: User = Depends(get_current_user)
):
    """Disconnect a Gmail account"""
    db_instance = database.get_db()
    
    # Verify account ownership
    account = await db_instance.gmail_accounts.find_one({
        "id": account_id,
        "user_id": current_user.id
    })
    
    if not account:
        raise HTTPException(status_code=404, detail="Gmail account not found")
    
    # Soft delete - set is_active to False
    await db_instance.gmail_accounts.update_one(
        {"id": account_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"success": True, "message": "Gmail account disconnected"}

@api_router.post("/gmail/create-drafts", response_model=GmailDraftResponse)
async def create_gmail_drafts(
    draft_request: GmailDraftRequest,
    current_user: User = Depends(get_current_user)
):
    """Create Gmail drafts for selected recipients"""
    db_instance = database.get_db()
    
    # Verify account ownership
    account = await db_instance.gmail_accounts.find_one({
        "id": draft_request.account_id,
        "user_id": current_user.id,
        "is_active": True
    })
    
    if not account:
        raise HTTPException(status_code=404, detail="Gmail account not found")
    
    # Verify campaign ownership
    campaign = await db_instance.campaigns.find_one({
        "id": draft_request.campaign_id,
        "user_id": current_user.id
    })
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Get recipients
    recipient_ids = draft_request.recipient_ids[:500]  # Limit to 500
    recipients = await db_instance.recipients.find(
        {
            "id": {"$in": recipient_ids},
            "campaign_id": draft_request.campaign_id
        },
        {"_id": 0}
    ).to_list(500)
    
    if not recipients:
        raise HTTPException(status_code=404, detail="No recipients found")
    
    # Create drafts
    results = await GmailService.create_drafts_bulk(
        db_instance,
        draft_request.account_id,
        recipients
    )
    
    return GmailDraftResponse(**results)

# ==================== ADMIN ENDPOINTS ====================

@api_router.get("/admin/users", response_model=List[UserResponse])
async def get_all_users(current_user: User = Depends(get_current_admin_user)):
    """Get all users (Admin only)"""
    db_instance = database.get_db()
    users = await db_instance.users.find({}, {"_id": 0, "password_hash": 0}).to_list(1000)
    
    for user in users:
        if isinstance(user.get('created_at'), str):
            user['created_at'] = datetime.fromisoformat(user['created_at'])
        if isinstance(user.get('updated_at'), str):
            user['updated_at'] = datetime.fromisoformat(user['updated_at'])
    
    return users

@api_router.get("/admin/stats", response_model=dict)
async def get_admin_stats(current_user: User = Depends(get_current_admin_user)):
    """Get platform statistics (Admin only)"""
    db_instance = database.get_db()
    
    total_users = await db_instance.users.count_documents({})
    total_campaigns = await db_instance.campaigns.count_documents({})
    total_emails = await db_instance.recipients.count_documents({})
    active_campaigns = await db_instance.campaigns.count_documents({"status": "processing"})
    
    # Get revenue (sum of completed transactions)
    transactions = await db_instance.transactions.find(
        {"status": PaymentStatus.COMPLETED.value},
        {"_id": 0, "amount": 1}
    ).to_list(10000)
    total_revenue = sum(t['amount'] for t in transactions)
    
    # Get total credits distributed
    users = await db_instance.users.find({}, {"_id": 0, "credits": 1}).to_list(10000)
    total_credits = sum(u.get('credits', 0) for u in users)
    
    return {
        "total_users": total_users,
        "total_campaigns": total_campaigns,
        "total_emails_generated": total_emails,
        "total_revenue": total_revenue,
        "active_campaigns": active_campaigns,
        "total_credits_distributed": total_credits
    }

@api_router.put("/admin/users/{user_id}/credits", response_model=dict)
async def update_user_credits(
    user_id: str,
    credits: int,
    current_user: User = Depends(get_current_admin_user)
):
    """Update user credits (Admin only)"""
    db_instance = database.get_db()
    
    user = await db_instance.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update credits
    await db_instance.users.update_one(
        {"id": user_id},
        {"$set": {"credits": credits, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"success": True, "message": f"Credits updated to {credits}"}

@api_router.post("/admin/users/{user_id}/add-credits", response_model=dict)
async def add_user_credits(
    user_id: str,
    credits: int,
    current_user: User = Depends(get_current_admin_user)
):
    """Add credits to user (Admin only)"""
    db_instance = database.get_db()
    
    user = await db_instance.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    new_credits = user.get('credits', 0) + credits
    
    await db_instance.users.update_one(
        {"id": user_id},
        {"$set": {"credits": new_credits, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"success": True, "new_credits": new_credits}

@api_router.post("/admin/users/{user_id}/deduct-credits", response_model=dict)
async def deduct_user_credits(
    user_id: str,
    credits: int,
    current_user: User = Depends(get_current_admin_user)
):
    """Deduct credits from user (Admin only)"""
    db_instance = database.get_db()
    
    user = await db_instance.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    current_credits = user.get('credits', 0)
    new_credits = max(0, current_credits - credits)
    
    await db_instance.users.update_one(
        {"id": user_id},
        {"$set": {"credits": new_credits, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"success": True, "new_credits": new_credits}

@api_router.put("/admin/users/{user_id}/status", response_model=dict)
async def update_user_status(
    user_id: str,
    is_active: bool,
    current_user: User = Depends(get_current_admin_user)
):
    """Enable/Disable user account (Admin only)"""
    db_instance = database.get_db()
    
    user = await db_instance.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db_instance.users.update_one(
        {"id": user_id},
        {"$set": {"is_active": is_active, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"success": True, "is_active": is_active}

@api_router.get("/admin/transactions", response_model=List[Transaction])
async def get_all_transactions(current_user: User = Depends(get_current_admin_user)):
    """Get all transactions (Admin only)"""
    db_instance = database.get_db()
    transactions = await db_instance.transactions.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    for transaction in transactions:
        if isinstance(transaction.get('created_at'), str):
            transaction['created_at'] = datetime.fromisoformat(transaction['created_at'])
    
    return transactions

@api_router.get("/admin/seo", response_model=SEOSettings)
async def get_seo_settings(current_user: User = Depends(get_current_admin_user)):
    """Get SEO settings (Admin only)"""
    db_instance = database.get_db()
    seo = await db_instance.seo_settings.find_one({}, {"_id": 0})
    
    if not seo:
        # Create default
        seo_settings = SEOSettings()
        seo_dict = seo_settings.model_dump()
        seo_dict['updated_at'] = seo_dict['updated_at'].isoformat()
        await db_instance.seo_settings.insert_one(seo_dict)
        return seo_settings
    
    if isinstance(seo.get('updated_at'), str):
        seo['updated_at'] = datetime.fromisoformat(seo['updated_at'])
    
    return SEOSettings(**seo)

@api_router.put("/admin/seo", response_model=SEOSettings)
async def update_seo_settings(
    seo_data: SEOSettings,
    current_user: User = Depends(get_current_admin_user)
):
    """Update SEO settings (Admin only)"""
    db_instance = database.get_db()
    
    seo_dict = seo_data.model_dump()
    seo_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db_instance.seo_settings.update_one(
        {},
        {"$set": seo_dict},
        upsert=True
    )
    
    return seo_data

# ==================== HEALTH CHECK ====================

@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "OutreachHub API"}

@api_router.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Welcome to OutreachHub API"}

# ==================== API ACCESS ENDPOINTS (with API Key Auth) ====================

from middleware.api_key_middleware import get_user_from_api_key

@api_router.post("/v1/campaigns", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def api_create_campaign(
    campaign_data: CampaignCreate,
    current_user: User = Depends(get_user_from_api_key)
):
    """Create a new campaign via API (requires API key)"""
    db_instance = database.get_db()
    
    # Check if user has sufficient credits
    required_credits = len(campaign_data.recipients)
    has_credits = await CreditService.has_sufficient_credits(db_instance, current_user.id, required_credits)
    
    if not has_credits:
        raise HTTPException(status_code=400, detail="Insufficient credits")
    
    # Create campaign
    campaign = Campaign(
        user_id=current_user.id,
        name=campaign_data.name,
        sender_profile=campaign_data.sender_profile,
        tone=campaign_data.tone,
        intent=campaign_data.intent,
        total_recipients=len(campaign_data.recipients)
    )
    
    campaign_dict = campaign.model_dump()
    campaign_dict['created_at'] = campaign_dict['created_at'].isoformat()
    campaign_dict['updated_at'] = campaign_dict['updated_at'].isoformat()
    
    await db_instance.campaigns.insert_one(campaign_dict)
    
    # Create recipients
    for recipient_data in campaign_data.recipients:
        recipient = Recipient(
            campaign_id=campaign.id,
            **recipient_data.model_dump()
        )
        
        recipient_dict = recipient.model_dump()
        recipient_dict['created_at'] = recipient_dict['created_at'].isoformat()
        
        await db_instance.recipients.insert_one(recipient_dict)
    
    # Create job
    job = await job_service.create_job(db_instance, campaign.id, len(campaign_data.recipients))
    
    # Update campaign with job_id
    await db_instance.campaigns.update_one(
        {"id": campaign.id},
        {"$set": {"job_id": job.id}}
    )
    
    # Enqueue campaign processing
    job_service.enqueue_campaign_processing(campaign.id, config.DB_NAME)
    
    return CampaignResponse(**campaign.model_dump())

@api_router.get("/v1/campaigns", response_model=List[CampaignResponse])
async def api_get_campaigns(current_user: User = Depends(get_user_from_api_key)):
    """Get user's campaigns via API (requires API key)"""
    db_instance = database.get_db()
    campaigns = await db_instance.campaigns.find(
        {"user_id": current_user.id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    for campaign in campaigns:
        if isinstance(campaign.get('created_at'), str):
            campaign['created_at'] = datetime.fromisoformat(campaign['created_at'])
        if isinstance(campaign.get('updated_at'), str):
            campaign['updated_at'] = datetime.fromisoformat(campaign['updated_at'])
    
    return campaigns

@api_router.get("/v1/campaigns/{campaign_id}", response_model=CampaignResponse)
async def api_get_campaign(campaign_id: str, current_user: User = Depends(get_user_from_api_key)):
    """Get campaign details via API (requires API key)"""
    db_instance = database.get_db()
    campaign = await db_instance.campaigns.find_one(
        {"id": campaign_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    if isinstance(campaign.get('created_at'), str):
        campaign['created_at'] = datetime.fromisoformat(campaign['created_at'])
    if isinstance(campaign.get('updated_at'), str):
        campaign['updated_at'] = datetime.fromisoformat(campaign['updated_at'])
    
    return campaign

@api_router.get("/v1/credits", response_model=dict)
async def api_get_credits(current_user: User = Depends(get_user_from_api_key)):
    """Get user's credit balance via API (requires API key)"""
    db_instance = database.get_db()
    credits = await CreditService.get_user_credits(db_instance, current_user.id)
    return {"credits": credits, "user_id": current_user.id}

# ==================== ADMIN - API KEY POOL MANAGEMENT ====================

@api_router.post("/admin/api-keys", response_model=ApiKeyPoolResponse)
async def create_api_key_pool(
    key_data: ApiKeyPoolCreate,
    current_user: User = Depends(get_current_admin_user)
):
    """Create new API key in pool (Admin only)"""
    db_instance = database.get_db()
    
    # Create new key
    key_pool = ApiKeyPool(**key_data.model_dump())
    key_dict = key_pool.model_dump()
    key_dict['created_at'] = key_dict['created_at'].isoformat()
    key_dict['updated_at'] = key_dict['updated_at'].isoformat()
    
    await db_instance.api_key_pool.insert_one(key_dict)
    
    logger.info(f"Admin {current_user.email} created new {key_data.key_type} key")
    
    # Mask the key in response
    response = ApiKeyPoolResponse(**key_dict)
    response.api_key = KeyPoolService.mask_api_key(response.api_key)
    
    return response

@api_router.get("/admin/api-keys", response_model=List[ApiKeyPoolResponse])
async def get_all_api_keys(
    key_type: Optional[str] = None,
    current_user: User = Depends(get_current_admin_user)
):
    """Get all API keys from pool (Admin only)"""
    db_instance = database.get_db()
    
    query = {}
    if key_type:
        query["key_type"] = key_type
    
    keys = await db_instance.api_key_pool.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    # Mask keys in response
    for key in keys:
        key['api_key'] = KeyPoolService.mask_api_key(key['api_key'])
        
        # Convert datetime strings if needed
        if isinstance(key.get('created_at'), str):
            key['created_at'] = datetime.fromisoformat(key['created_at'])
        if isinstance(key.get('updated_at'), str):
            key['updated_at'] = datetime.fromisoformat(key['updated_at'])
        if key.get('last_used') and isinstance(key['last_used'], str):
            key['last_used'] = datetime.fromisoformat(key['last_used'])
        if key.get('last_failure') and isinstance(key['last_failure'], str):
            key['last_failure'] = datetime.fromisoformat(key['last_failure'])
    
    return keys

@api_router.get("/admin/api-keys/{key_id}", response_model=ApiKeyPoolResponse)
async def get_api_key_by_id(
    key_id: str,
    current_user: User = Depends(get_current_admin_user)
):
    """Get specific API key details (Admin only)"""
    db_instance = database.get_db()
    
    key = await db_instance.api_key_pool.find_one({"id": key_id}, {"_id": 0})
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    # Convert datetime strings if needed
    if isinstance(key.get('created_at'), str):
        key['created_at'] = datetime.fromisoformat(key['created_at'])
    if isinstance(key.get('updated_at'), str):
        key['updated_at'] = datetime.fromisoformat(key['updated_at'])
    if key.get('last_used') and isinstance(key['last_used'], str):
        key['last_used'] = datetime.fromisoformat(key['last_used'])
    if key.get('last_failure') and isinstance(key['last_failure'], str):
        key['last_failure'] = datetime.fromisoformat(key['last_failure'])
    
    # Mask key
    key['api_key'] = KeyPoolService.mask_api_key(key['api_key'])
    
    return ApiKeyPoolResponse(**key)

@api_router.put("/admin/api-keys/{key_id}", response_model=ApiKeyPoolResponse)
async def update_api_key(
    key_id: str,
    key_update: ApiKeyPoolUpdate,
    current_user: User = Depends(get_current_admin_user)
):
    """Update API key in pool (Admin only)"""
    db_instance = database.get_db()
    
    # Check if key exists
    existing_key = await db_instance.api_key_pool.find_one({"id": key_id})
    if not existing_key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    # Build update data
    update_data = {k: v for k, v in key_update.model_dump().items() if v is not None}
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    # Update key
    await db_instance.api_key_pool.update_one(
        {"id": key_id},
        {"$set": update_data}
    )
    
    logger.info(f"Admin {current_user.email} updated API key {key_id}")
    
    # Get updated key
    updated_key = await db_instance.api_key_pool.find_one({"id": key_id}, {"_id": 0})
    
    # Convert datetime strings
    if isinstance(updated_key.get('created_at'), str):
        updated_key['created_at'] = datetime.fromisoformat(updated_key['created_at'])
    if isinstance(updated_key.get('updated_at'), str):
        updated_key['updated_at'] = datetime.fromisoformat(updated_key['updated_at'])
    if updated_key.get('last_used') and isinstance(updated_key['last_used'], str):
        updated_key['last_used'] = datetime.fromisoformat(updated_key['last_used'])
    if updated_key.get('last_failure') and isinstance(updated_key['last_failure'], str):
        updated_key['last_failure'] = datetime.fromisoformat(updated_key['last_failure'])
    
    # Mask key
    updated_key['api_key'] = KeyPoolService.mask_api_key(updated_key['api_key'])
    
    return ApiKeyPoolResponse(**updated_key)

@api_router.delete("/admin/api-keys/{key_id}")
async def delete_api_key(
    key_id: str,
    current_user: User = Depends(get_current_admin_user)
):
    """Delete API key from pool (Admin only)"""
    db_instance = database.get_db()
    
    result = await db_instance.api_key_pool.delete_one({"id": key_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="API key not found")
    
    logger.info(f"Admin {current_user.email} deleted API key {key_id}")
    
    return {"success": True, "message": "API key deleted successfully"}

@api_router.get("/admin/api-keys-stats/{key_type}")
async def get_key_pool_stats(
    key_type: str,
    current_user: User = Depends(get_current_admin_user)
):
    """Get statistics for a specific key pool (Admin only)"""
    db_instance = database.get_db()
    
    try:
        key_type_enum = ApiKeyType(key_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid key type. Must be one of: {', '.join([e.value for e in ApiKeyType])}")
    
    stats = await KeyPoolService.get_pool_stats(db_instance, key_type_enum)
    
    return stats

@api_router.post("/admin/api-keys/{key_id}/reset-failures")
async def reset_key_failures(
    key_id: str,
    current_user: User = Depends(get_current_admin_user)
):
    """Reset failure count for an API key (Admin only)"""
    db_instance = database.get_db()
    
    # Check if key exists
    key = await db_instance.api_key_pool.find_one({"id": key_id})
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    await KeyPoolService.reset_key_failures(db_instance, key_id)
    
    logger.info(f"Admin {current_user.email} reset failures for API key {key_id}")
    
    return {"success": True, "message": "Failure count reset successfully"}

# Include router in app
app.include_router(api_router)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup/Shutdown Events
@app.on_event("startup")
async def startup_event():
    await database.connect_db()
    logger.info("Application started successfully")
    
    # Create default admin user
    db_instance = database.get_db()
    admin_exists = await db_instance.users.find_one({"email": config.ADMIN_EMAIL})
    if not admin_exists:
        admin_user = await AuthService.create_user(
            db_instance,
            UserCreate(email=config.ADMIN_EMAIL, password=config.ADMIN_PASSWORD),
            role=UserRole.ADMIN
        )
        logger.info(f"Default admin user created: {config.ADMIN_EMAIL}")
    
    # Create default plans
    plans_exist = await db_instance.plans.count_documents({})
    if plans_exist == 0:
        default_plans = [
            Plan(
                name="Free",
                type=PlanType.FREE,
                price=0.0,
                credits=20,
                description="Get started with 20 free credits",
                features=["20 free credits", "Basic email generation", "CSV upload"]
            ),
            Plan(
                name="Basic",
                type=PlanType.BASIC,
                price=5.0,
                credits=50,
                description="Perfect for small outreach campaigns",
                features=["50 email credits", "Advanced personalization", "CSV upload", "Email support"]
            ),
            Plan(
                name="Pro",
                type=PlanType.PRO,
                price=15.0,
                credits=200,
                description="For growing teams",
                features=["200 email credits", "Priority processing", "API access", "Priority support"]
            ),
            Plan(
                name="Enterprise",
                type=PlanType.ENTERPRISE,
                price=50.0,
                credits=1000,
                description="For large-scale operations",
                features=["1000 email credits", "Unlimited API access", "Custom integrations", "Dedicated support"]
            )
        ]
        
        for plan in default_plans:
            plan_dict = plan.model_dump()
            plan_dict['created_at'] = plan_dict['created_at'].isoformat()
            await db_instance.plans.insert_one(plan_dict)
        
        logger.info("Default plans created")

@app.on_event("shutdown")
async def shutdown_event():
    await database.close_db()
    logger.info("Application shutdown")
