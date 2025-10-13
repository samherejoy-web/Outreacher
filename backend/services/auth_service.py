from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta, timezone
from typing import Optional
from models import User, UserCreate, UserRole
from config import config
import logging

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    """Service for authentication operations (Single Responsibility Principle)"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRATION_HOURS)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def decode_token(token: str) -> Optional[dict]:
        try:
            payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
            return payload
        except JWTError as e:
            logger.error(f"JWT decode error: {e}")
            return None
    
    @staticmethod
    async def create_user(db, user_data: UserCreate, role: UserRole = UserRole.USER) -> User:
        """Create a new user with hashed password"""
        user = User(
            email=user_data.email,
            password_hash=AuthService.hash_password(user_data.password),
            role=role,
            credits=config.FREE_CREDITS
        )
        
        # Save to database
        user_dict = user.model_dump()
        user_dict['created_at'] = user_dict['created_at'].isoformat()
        user_dict['updated_at'] = user_dict['updated_at'].isoformat()
        
        await db.users.insert_one(user_dict)
        return user
    
    @staticmethod
    async def authenticate_user(db, email: str, password: str) -> Optional[User]:
        """Authenticate user by email and password"""
        user_dict = await db.users.find_one({"email": email})
        if not user_dict:
            return None
        
        if not AuthService.verify_password(password, user_dict['password_hash']):
            return None
        
        # Check if user is active
        if not user_dict.get('is_active', True):
            return None
        
        # Convert datetime strings back to datetime objects
        if isinstance(user_dict.get('created_at'), str):
            user_dict['created_at'] = datetime.fromisoformat(user_dict['created_at'])
        if isinstance(user_dict.get('updated_at'), str):
            user_dict['updated_at'] = datetime.fromisoformat(user_dict['updated_at'])
        
        return User(**user_dict)
    
    @staticmethod
    async def get_user_by_id(db, user_id: str) -> Optional[User]:
        """Get user by ID"""
        user_dict = await db.users.find_one({"id": user_id})
        if not user_dict:
            return None
        
        if isinstance(user_dict.get('created_at'), str):
            user_dict['created_at'] = datetime.fromisoformat(user_dict['created_at'])
        if isinstance(user_dict.get('updated_at'), str):
            user_dict['updated_at'] = datetime.fromisoformat(user_dict['updated_at'])
        
        return User(**user_dict)
    
    @staticmethod
    async def get_user_by_email(db, email: str) -> Optional[User]:
        """Get user by email"""
        user_dict = await db.users.find_one({"email": email})
        if not user_dict:
            return None
        
        if isinstance(user_dict.get('created_at'), str):
            user_dict['created_at'] = datetime.fromisoformat(user_dict['created_at'])
        if isinstance(user_dict.get('updated_at'), str):
            user_dict['updated_at'] = datetime.fromisoformat(user_dict['updated_at'])
        
        return User(**user_dict)