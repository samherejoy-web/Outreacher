from typing import Optional, Dict, Any
from datetime import datetime, timezone
import logging
from models import ApiKeyType, ApiKeyStatus

logger = logging.getLogger(__name__)

class KeyPoolService:
    """Service for managing API key pools with smart selection and failover"""
    
    @staticmethod
    async def get_next_key(db, key_type: ApiKeyType) -> Optional[Dict[str, Any]]:
        """
        Get next available API key from pool using round-robin strategy
        Automatically skips inactive/failed keys
        """
        try:
            # Find active keys, sorted by usage count (least used first)
            keys = await db.api_key_pool.find({
                "key_type": key_type,
                "status": ApiKeyStatus.ACTIVE
            }).sort("usage_count", 1).to_list(100)
            
            if not keys:
                logger.error(f"No active {key_type} keys available in pool")
                return None
            
            # Return the least used key
            selected_key = keys[0]
            
            # Update usage count and last_used
            await db.api_key_pool.update_one(
                {"id": selected_key['id']},
                {
                    "$inc": {"usage_count": 1},
                    "$set": {
                        "last_used": datetime.now(timezone.utc).isoformat(),
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            
            logger.info(f"Selected {key_type} key: {selected_key['id']} (usage: {selected_key['usage_count']})")
            return selected_key
            
        except Exception as e:
            logger.error(f"Error getting key from pool: {e}")
            return None
    
    @staticmethod
    async def mark_key_failed(db, key_id: str, auto_disable: bool = True):
        """
        Mark a key as failed and optionally disable it after threshold
        """
        try:
            update_data = {
                "$inc": {"failure_count": 1},
                "$set": {
                    "last_failure": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
            
            # Auto-disable key if failure count exceeds threshold (e.g., 5 failures)
            if auto_disable:
                key = await db.api_key_pool.find_one({"id": key_id})
                if key and key.get('failure_count', 0) >= 4:  # Will be 5 after increment
                    update_data["$set"]["status"] = ApiKeyStatus.FAILED
                    logger.warning(f"Auto-disabled key {key_id} due to repeated failures")
            
            await db.api_key_pool.update_one(
                {"id": key_id},
                update_data
            )
            
            logger.warning(f"Marked key {key_id} as failed")
            
        except Exception as e:
            logger.error(f"Error marking key as failed: {e}")
    
    @staticmethod
    async def reset_key_failures(db, key_id: str):
        """Reset failure count for a key (useful when key is fixed)"""
        try:
            await db.api_key_pool.update_one(
                {"id": key_id},
                {
                    "$set": {
                        "failure_count": 0,
                        "status": ApiKeyStatus.ACTIVE,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            logger.info(f"Reset failures for key {key_id}")
        except Exception as e:
            logger.error(f"Error resetting key failures: {e}")
    
    @staticmethod
    async def get_pool_stats(db, key_type: ApiKeyType) -> Dict[str, Any]:
        """Get statistics for a key pool"""
        try:
            total = await db.api_key_pool.count_documents({"key_type": key_type})
            active = await db.api_key_pool.count_documents({
                "key_type": key_type,
                "status": ApiKeyStatus.ACTIVE
            })
            inactive = await db.api_key_pool.count_documents({
                "key_type": key_type,
                "status": ApiKeyStatus.INACTIVE
            })
            failed = await db.api_key_pool.count_documents({
                "key_type": key_type,
                "status": ApiKeyStatus.FAILED
            })
            
            # Get total usage
            pipeline = [
                {"$match": {"key_type": key_type}},
                {"$group": {
                    "_id": None,
                    "total_usage": {"$sum": "$usage_count"},
                    "total_failures": {"$sum": "$failure_count"}
                }}
            ]
            
            stats = await db.api_key_pool.aggregate(pipeline).to_list(1)
            total_usage = stats[0]['total_usage'] if stats else 0
            total_failures = stats[0]['total_failures'] if stats else 0
            
            return {
                "key_type": key_type,
                "total_keys": total,
                "active_keys": active,
                "inactive_keys": inactive,
                "failed_keys": failed,
                "total_usage": total_usage,
                "total_failures": total_failures
            }
            
        except Exception as e:
            logger.error(f"Error getting pool stats: {e}")
            return {}
    
    @staticmethod
    def mask_api_key(api_key: str) -> str:
        """Mask API key for display (show first 8 and last 4 characters)"""
        if len(api_key) <= 12:
            return api_key[:4] + "..." + api_key[-2:]
        return api_key[:8] + "..." + api_key[-4:]
