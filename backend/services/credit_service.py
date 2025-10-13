from typing import Optional
from models import User
import logging

logger = logging.getLogger(__name__)

class CreditService:
    """Service for credit management (Single Responsibility Principle)"""
    
    @staticmethod
    async def get_user_credits(db, user_id: str) -> int:
        """Get user's current credit balance"""
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "credits": 1})
        return user.get('credits', 0) if user else 0
    
    @staticmethod
    async def add_credits(db, user_id: str, amount: int) -> bool:
        """Add credits to user account"""
        try:
            result = await db.users.update_one(
                {"id": user_id},
                {"$inc": {"credits": amount}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error adding credits: {e}")
            return False
    
    @staticmethod
    async def deduct_credits(db, user_id: str, amount: int) -> bool:
        """Deduct credits from user account (with validation)"""
        try:
            # Check if user has enough credits
            current_credits = await CreditService.get_user_credits(db, user_id)
            if current_credits < amount:
                logger.warning(f"Insufficient credits for user {user_id}")
                return False
            
            result = await db.users.update_one(
                {"id": user_id, "credits": {"$gte": amount}},
                {"$inc": {"credits": -amount}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error deducting credits: {e}")
            return False
    
    @staticmethod
    async def has_sufficient_credits(db, user_id: str, required_credits: int) -> bool:
        """Check if user has sufficient credits"""
        current_credits = await CreditService.get_user_credits(db, user_id)
        return current_credits >= required_credits