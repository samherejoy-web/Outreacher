from agents.base_agent import BaseAgent, AgentState
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class ValidationAgent(BaseAgent):
    """Validation Agent - Validates generated emails and campaign completion"""
    
    def __init__(self, db):
        super().__init__("ValidationAgent")
        self.db = db
    
    async def execute(self, state: AgentState) -> AgentState:
        """Validate campaign completion and update final status"""
        self.validate_input(state, ["campaign_id", "processed_count"])
        
        campaign_id = state.get("campaign_id")
        processed_count = state.get("processed_count", 0)
        failed_count = state.get("failed_count", 0)
        
        self.logger.info(f"Validating campaign {campaign_id}")
        
        # Get campaign
        campaign = await self.db.campaigns.find_one({"id": campaign_id})
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        total_recipients = campaign.get('total_recipients', 0)
        
        # Determine final status
        if processed_count == 0:
            final_status = "failed"
        elif processed_count == total_recipients:
            final_status = "completed"
        elif processed_count > 0:
            final_status = "completed"
        else:
            final_status = "failed"
        
        # Update campaign final status
        await self.db.campaigns.update_one(
            {"id": campaign_id},
            {
                "$set": {
                    "status": final_status,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        # Update job status if exists
        if campaign.get('job_id'):
            job_status = "finished" if final_status == "completed" else "failed"
            await self.db.jobs.update_one(
                {"id": campaign['job_id']},
                {
                    "$set": {
                        "status": job_status,
                        "progress": 100 if final_status == "completed" else processed_count / total_recipients * 100,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
        
        state.update("final_status", final_status)
        state.update("validation_complete", True)
        
        self.logger.info(f"Campaign {campaign_id} validated. Status: {final_status}")
        
        return state
