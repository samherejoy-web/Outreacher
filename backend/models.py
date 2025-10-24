from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid

# Enums
class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"

class PlanType(str, Enum):
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"

class CampaignStatus(str, Enum):
    DRAFT = "draft"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class JobStatus(str, Enum):
    QUEUED = "queued"
    STARTED = "started"
    FINISHED = "finished"
    FAILED = "failed"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"

# User Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    password_hash: str
    role: UserRole = UserRole.USER
    credits: int = 20
    current_plan: PlanType = PlanType.FREE
    api_key: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class PasswordChange(BaseModel):
    current_password: str
    new_password: str

# OTP Models
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str
    new_password: str

class UserResponse(BaseModel):
    id: str
    email: str
    role: UserRole
    credits: int
    current_plan: PlanType
    api_key: Optional[str]
    is_active: bool
    created_at: datetime

# Plan Models
class Plan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    type: PlanType
    price: float
    credits: int
    description: str
    features: List[str]
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Transaction Models
class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    plan_id: str
    amount: float
    credits: int
    payment_method: str = "paypal"
    payment_id: Optional[str] = None
    status: PaymentStatus = PaymentStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Recipient Models
class Recipient(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_id: str
    first_name: str
    last_name: str
    email: Optional[str] = None
    company_domain: Optional[str] = None
    linkedin_url: Optional[str] = None
    job_title: Optional[str] = None
    industry: Optional[str] = None
    scraped_data: Optional[Dict[str, Any]] = None
    email_subject: Optional[str] = None
    email_body: Optional[str] = None
    email_draft: Optional[str] = None
    gmail_draft_id: Optional[str] = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class RecipientCreate(BaseModel):
    first_name: str
    last_name: str
    email: Optional[str] = None
    company_domain: Optional[str] = None
    linkedin_url: Optional[str] = None
    job_title: Optional[str] = None
    industry: Optional[str] = None

# Campaign Models
class Campaign(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    sender_profile: Dict[str, Any]  # company_url, linkedin_url, text_input
    tone: str = "professional"
    intent: str = "introduction"
    status: CampaignStatus = CampaignStatus.DRAFT
    total_recipients: int = 0
    processed_recipients: int = 0
    credits_used: int = 0
    job_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CampaignCreate(BaseModel):
    name: str
    sender_profile: Dict[str, Any]
    tone: str = "professional"
    intent: str = "introduction"
    recipients: List[RecipientCreate]

class CampaignResponse(BaseModel):
    id: str
    name: str
    sender_profile: Dict[str, Any]
    tone: str
    intent: str
    status: CampaignStatus
    total_recipients: int
    processed_recipients: int
    credits_used: int
    created_at: datetime
    updated_at: datetime

# Job Models
class Job(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_id: str
    status: JobStatus = JobStatus.QUEUED
    progress: int = 0
    total_tasks: int = 0
    completed_tasks: int = 0
    error_message: Optional[str] = None
    estimated_completion: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# API Key Models  
class APIKey(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    key: str
    name: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_used: Optional[datetime] = None

class APIKeyCreate(BaseModel):
    name: str

# SEO Models
class SEOSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    meta_title: str = "OutreachHub - AI-Powered Cold Email Generator"
    meta_description: str = "Generate hyper-personalized cold emails at scale using AI"
    meta_keywords: List[str] = ["cold email", "email generator", "AI", "outreach"]
    og_image: Optional[str] = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Token Response
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# Gmail Integration Models
class GmailAccount(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    email: str
    access_token: str
    refresh_token: str
    token_expiry: datetime
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class GmailAccountResponse(BaseModel):
    id: str
    email: str
    is_active: bool
    created_at: datetime

class GmailDraftRequest(BaseModel):
    account_id: str
    recipient_ids: List[str]  # List of recipient IDs to create drafts for
    campaign_id: str

class GmailDraftResponse(BaseModel):
    success: bool
    created_count: int
    failed_count: int
    errors: Optional[List[Dict[str, str]]] = None

# API Key Pool Models
class ApiKeyType(str, Enum):
    BRIGHTDATA = "brightdata"
    GROQ = "groq"

class ApiKeyStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"

class ApiKeyPool(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    key_type: ApiKeyType
    api_key: str
    label: Optional[str] = None  # Optional label for identification
    status: ApiKeyStatus = ApiKeyStatus.ACTIVE
    usage_count: int = 0
    failure_count: int = 0
    last_used: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ApiKeyPoolCreate(BaseModel):
    key_type: ApiKeyType
    api_key: str
    label: Optional[str] = None

class ApiKeyPoolUpdate(BaseModel):
    api_key: Optional[str] = None
    label: Optional[str] = None
    status: Optional[ApiKeyStatus] = None

class ApiKeyPoolResponse(BaseModel):
    id: str
    key_type: ApiKeyType
    api_key: str  # Will be masked in response
    label: Optional[str] = None
    status: ApiKeyStatus
    usage_count: int
    failure_count: int
    last_used: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
