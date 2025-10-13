import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from agents.orchestrator import CampaignOrchestrator
from services.credit_service import CreditService
from datetime import datetime, timezone
import logging
import os

logger = logging.getLogger(__name__)

def process_campaign(campaign_id: str, db_name: str):
    """Process campaign using multi-agent orchestration"""
    try:
        asyncio.run(_process_campaign_async(campaign_id, db_name))
    except Exception as e:
        logger.error(f"Error in campaign worker: {e}")
        raise

async def _process_campaign_async(campaign_id: str, db_name: str):
    """Async campaign processing using orchestrator"""
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    try:
        # Get campaign
        campaign = await db.campaigns.find_one({"id": campaign_id})
        if not campaign:
            logger.error(f"Campaign {campaign_id} not found")
            return
        
        # Update campaign status to processing
        await db.campaigns.update_one(
            {"id": campaign_id},
            {"$set": {"status": "processing", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Update job status
        if campaign.get('job_id'):
            await db.jobs.update_one(
                {"id": campaign['job_id']},
                {"$set": {"status": "started", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        # Use orchestrator to process campaign
        orchestrator = CampaignOrchestrator(db)
        result = await orchestrator.process_campaign(campaign_id)
        
        # Deduct credits (1 credit per processed recipient)
        processed_count = result.get('processed_count', 0)
        if processed_count > 0:
            await CreditService.deduct_credits(db, campaign['user_id'], processed_count)
            await db.campaigns.update_one(
                {"id": campaign_id},
                {"$set": {"credits_used": processed_count}}
            )
        
        # Update campaign status based on orchestrator result
        final_status = "completed" if result.get('status') == 'completed' else "failed"
        await db.campaigns.update_one(
            {"id": campaign_id},
            {"$set": {
                "status": final_status,
                "processed_recipients": processed_count,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Update job status
        if campaign.get('job_id'):
            await db.jobs.update_one(
                {"id": campaign['job_id']},
                {"$set": {
                    "status": "finished" if final_status == "completed" else "failed",
                    "progress": 100 if final_status == "completed" else 0,
                    "completed_tasks": processed_count,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        logger.info(f"Campaign {campaign_id} processed via orchestrator: {result}")
        
    except Exception as e:
        logger.error(f"Error processing campaign {campaign_id}: {e}")
        
        # Mark campaign as failed
        await db.campaigns.update_one(
            {"id": campaign_id},
            {"$set": {"status": "failed", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Mark job as failed
        if campaign and campaign.get('job_id'):
            await db.jobs.update_one(
                {"id": campaign['job_id']},
                {"$set": {"status": "failed", "error_message": str(e), "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        raise
    finally:
        client.close()