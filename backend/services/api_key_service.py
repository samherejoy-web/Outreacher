from typing import Optional
from models import APIKey
import secrets
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class APIKeyService:
    """Service for API key management (Single Responsibility Principle)"""
    
    @staticmethod
    def generate_api_key() -> str:
        """Generate a secure API key"""
        return f"oh_{secrets.token_urlsafe(32)}"
    
    @staticmethod
    async def create_api_key(db, user_id: str, name: str) -> APIKey:
        """Create a new API key for user"""
        api_key = APIKey(
            user_id=user_id,
            key=APIKeyService.generate_api_key(),
            name=name
        )
        
        api_key_dict = api_key.model_dump()
        api_key_dict['created_at'] = api_key_dict['created_at'].isoformat()
        if api_key_dict.get('last_used'):
            api_key_dict['last_used'] = api_key_dict['last_used'].isoformat()
        
        await db.api_keys.insert_one(api_key_dict)
        return api_key
    
    @staticmethod
    async def validate_api_key(db, key: str) -> Optional[str]:
        """Validate API key and return user_id if valid"""
        api_key = await db.api_keys.find_one({"key": key, "is_active": True})
        if not api_key:
            return None
        
        # Update last_used timestamp
        await db.api_keys.update_one(
            {"key": key},
            {"$set": {"last_used": datetime.now(timezone.utc).isoformat()}}
        )
        
        return api_key['user_id']
    
    @staticmethod
    async def revoke_api_key(db, key: str, user_id: str) -> bool:
        """Revoke an API key"""
        try:
            result = await db.api_keys.update_one(
                {"key": key, "user_id": user_id},
                {"$set": {"is_active": False}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error revoking API key: {e}")
            return False
    
    @staticmethod
    async def get_user_api_keys(db, user_id: str) -> list:
        """Get all API keys for a user"""
        keys = await db.api_keys.find({"user_id": user_id}, {"_id": 0}).to_list(100)
        return keys