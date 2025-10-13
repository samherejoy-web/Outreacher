from fastapi import HTTPException, Header, Depends
from typing import Optional
from services.api_key_service import APIKeyService
from database import db as database
import logging

logger = logging.getLogger(__name__)


async def verify_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    """
    Middleware to verify API key authentication
    Returns user_id if valid
    """
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key required")
    
    db_instance = database.get_db()
    user_id = await APIKeyService.validate_api_key(db_instance, x_api_key)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or inactive API key")
    
    logger.info(f"API key authenticated for user: {user_id}")
    return user_id


async def get_user_from_api_key(user_id: str = Depends(verify_api_key)):
    """Get user from API key authentication"""
    from services.auth_service import AuthService
    
    db_instance = database.get_db()
    user = await AuthService.get_user_by_id(db_instance, user_id)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user
