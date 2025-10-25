from typing import Optional, Dict, Any
from models import Job, JobStatus, Campaign, CampaignStatus
from rq import Queue
from redis import Redis, ConnectionPool
from config import config
import logging
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)

# Create Redis connection pool for better performance with 10K+ users
redis_pool = ConnectionPool(
    host=config.REDIS_HOST,
    port=config.REDIS_PORT,
    db=config.REDIS_DB,
    max_connections=config.REDIS_MAX_CONNECTIONS,
    decode_responses=False
)

class JobService:
    """Service for background job management (Single Responsibility Principle)"""
    
    def __init__(self):
        # Use connection pool instead of direct connection
        self.redis_conn = Redis(connection_pool=redis_pool)
        self.queue = Queue(connection=self.redis_conn)
    
    async def create_job(self, db, campaign_id: str, total_tasks: int) -> Job:
        """Create a new job record"""
        # Estimate completion time (assume 10 seconds per task)
        estimated_completion = datetime.now(timezone.utc) + timedelta(seconds=total_tasks * 10)
        
        job = Job(
            campaign_id=campaign_id,
            total_tasks=total_tasks,
            estimated_completion=estimated_completion
        )
        
        job_dict = job.model_dump()
        job_dict['created_at'] = job_dict['created_at'].isoformat()
        job_dict['updated_at'] = job_dict['updated_at'].isoformat()
        if job_dict.get('estimated_completion'):
            job_dict['estimated_completion'] = job_dict['estimated_completion'].isoformat()
        
        await db.jobs.insert_one(job_dict)
        return job
    
    async def update_job_progress(self, db, job_id: str, completed_tasks: int) -> bool:
        """Update job progress"""
        try:
            job = await db.jobs.find_one({"id": job_id})
            if not job:
                return False
            
            progress = int((completed_tasks / job['total_tasks']) * 100) if job['total_tasks'] > 0 else 0
            
            await db.jobs.update_one(
                {"id": job_id},
                {
                    "$set": {
                        "completed_tasks": completed_tasks,
                        "progress": progress,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            return True
        except Exception as e:
            logger.error(f"Error updating job progress: {e}")
            return False
    
    async def complete_job(self, db, job_id: str) -> bool:
        """Mark job as completed"""
        try:
            await db.jobs.update_one(
                {"id": job_id},
                {
                    "$set": {
                        "status": JobStatus.FINISHED.value,
                        "progress": 100,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            return True
        except Exception as e:
            logger.error(f"Error completing job: {e}")
            return False
    
    async def fail_job(self, db, job_id: str, error_message: str) -> bool:
        """Mark job as failed"""
        try:
            await db.jobs.update_one(
                {"id": job_id},
                {
                    "$set": {
                        "status": JobStatus.FAILED.value,
                        "error_message": error_message,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            return True
        except Exception as e:
            logger.error(f"Error failing job: {e}")
            return False
    
    async def get_job_status(self, db, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job status"""
        job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
        return job
    
    def enqueue_campaign_processing(self, campaign_id: str, db_name: str) -> str:
        """Enqueue campaign processing job"""
        try:
            from workers.campaign_worker import process_campaign
            
            job = self.queue.enqueue(
                process_campaign,
                campaign_id,
                db_name,
                job_timeout='1h'
            )
            return job.id
        except Exception as e:
            logger.error(f"Error enqueueing campaign: {e}")
            return None