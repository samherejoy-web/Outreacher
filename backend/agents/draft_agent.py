from agents.base_agent import BaseAgent, AgentState
from services.email_generator_service import EmailGeneratorService
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class DraftAgent(BaseAgent):
    """Draft Agent - Generates hyper-personalized email drafts"""
    
    def __init__(self, db):
        super().__init__("DraftAgent")
        self.db = db
    
    async def execute(self, state: AgentState) -> AgentState:
        """Generate personalized email drafts for all recipients"""
        self.validate_input(state, ["recipients", "sender_profile", "tone", "intent", "campaign_id"])
        
        campaign_id = state.get("campaign_id")
        recipients = state.get("recipients", [])
        sender_profile = state.get("sender_profile", {})
        tone = state.get("tone", "professional")
        intent = state.get("intent", "introduction")
        
        sender_company_data = state.get("sender_company_data", {})
        if sender_company_data:
            if 'scraped_data' not in sender_profile:
                sender_profile['scraped_data'] = {}
            sender_profile['scraped_data']['company_data'] = sender_company_data
        
        self.logger.info(f"Generating emails for {len(recipients)} recipients")
        
        processed_count = 0
        failed_count = 0
        
        for recipient in recipients:
            try:
                recipient_doc = await self.db.recipients.find_one({"id": recipient['id']})
                if recipient_doc:
                    recipient = recipient_doc
                
                email_result = await EmailGeneratorService.generate_email(
                    self.db,
                    sender_profile,
                    recipient,
                    tone,
                    intent
                )
                
                # Update recipient with parsed email data
                await self.db.recipients.update_one(
                    {"id": recipient['id']},
                    {
                        "$set": {
                            "email_subject": email_result.get("subject", ""),
                            "email_body": email_result.get("body", ""),
                            "email_draft": email_result.get("full_content", ""),
                            "status": "completed",
                            "processed_at": datetime.now(timezone.utc).isoformat()
                        }
                    }
                )
                
                processed_count += 1
                
            except Exception as e:
                self.logger.error(f"Failed to generate email for recipient {recipient.get('id')}: {e}")
                await self.db.recipients.update_one(
                    {"id": recipient['id']},
                    {"$set": {"status": "failed", "error": str(e)}}
                )
                failed_count += 1
        
        await self.db.campaigns.update_one(
            {"id": campaign_id},
            {
                "$set": {
                    "processed_recipients": processed_count,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        state.update("processed_count", processed_count)
        state.update("failed_count", failed_count)
        
        self.logger.info(f"Draft generation complete. Processed: {processed_count}, Failed: {failed_count}")
        
        return state
