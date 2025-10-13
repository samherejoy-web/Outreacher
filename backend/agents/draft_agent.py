from agents.base_agent import BaseAgent, AgentState
from services.email_generator_service import EmailGeneratorService
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class DraftAgent(BaseAgent):
    """
    Draft Agent - Generates hyper-personalized email drafts
    Uses Groq LLM with scraped profile data, recent posts, and company information
    """
    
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
        
        # Add sender company data to profile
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
                # Fetch latest scraped data from database
                recipient_doc = await self.db.recipients.find_one({"id": recipient['id']})
                if recipient_doc:
                    recipient = recipient_doc
                
                # Generate email using enhanced context
                email_content = await self._generate_personalized_email(
                    sender_profile,
                    recipient,
                    tone,
                    intent
                )
                
                # Update recipient with email draft
                await self.db.recipients.update_one(
                    {"id": recipient['id']},
                    {
                        "$set": {
                            "email_draft": email_content,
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
        
        # Update campaign progress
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
    
    async def _generate_personalized_email(
        self,
        sender_profile: dict,
        recipient: dict,
        tone: str,
        intent: str
    ) -> str:
        """
        Generate hyper-personalized email with advanced context
        """
        from groq import AsyncGroq
        from config import config
        
        client = AsyncGroq(api_key=config.GROQ_API_KEY)
        
        # Build enhanced context
        prompt = self._build_email_prompt(sender_profile, recipient, tone, intent)
        
        # Call Groq API
        response = await client.chat.completions.create(
            model=config.GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert cold email writer specializing in hyper-personalized B2B outreach. You analyze recipient profiles, recent activities, and company information to craft compelling, natural-sounding emails that feel personally written."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=600
        )
        
        return response.choices[0].message.content
    
    def _build_email_prompt(
        self,
        sender_profile: dict,
        recipient: dict,
        tone: str,
        intent: str
    ) -> str:
        """Build comprehensive prompt with all context"""
        
        # Extract sender context
        sender_context = self._extract_sender_context(sender_profile)
        
        # Extract recipient context  
        recipient_context = self._extract_recipient_context(recipient)
        
        prompt = f"""Generate a hyper-personalized cold email based on the following detailed information:

SENDER INFORMATION:
{sender_context}

RECIPIENT INFORMATION:
{recipient_context}

EMAIL PARAMETERS:
- Tone: {tone}
- Intent: {intent}

INSTRUCTIONS:
1. Write a highly personalized email (150-200 words)
2. Reference specific details from the recipient's profile or recent activities
3. Show genuine understanding of their company/industry
4. Make a clear connection between sender and recipient value propositions
5. Include a compelling, low-friction call-to-action
6. Use natural, conversational language - avoid corporate jargon
7. Create an attention-grabbing subject line
8. DO NOT use generic templates or obvious AI patterns

FORMAT:
Subject: [compelling subject line]

[email body]

Generate the email now:"""
        
        return prompt
    
    def _extract_sender_context(self, sender_profile: dict) -> str:
        """Extract and format sender context"""
        parts = []
        
        if sender_profile.get('company_url'):
            parts.append(f"Company Website: {sender_profile['company_url']}")
        
        if sender_profile.get('linkedin_url'):
            parts.append(f"LinkedIn: {sender_profile['linkedin_url']}")
        
        if sender_profile.get('text_input'):
            parts.append(f"About Sender: {sender_profile['text_input']}")
        
        # Add scraped company data
        scraped = sender_profile.get('scraped_data', {})
        company_data = scraped.get('company_data', {})
        
        if company_data.get('title'):
            parts.append(f"Company Name: {company_data['title']}")
        
        if company_data.get('description'):
            parts.append(f"Company Description: {company_data['description'][:300]}")
        
        if company_data.get('content'):
            parts.append(f"Company Info: {company_data['content'][:500]}")
        
        return "\n".join(parts) if parts else "Limited sender information available"
    
    def _extract_recipient_context(self, recipient: dict) -> str:
        """Extract and format recipient context"""
        parts = []
        
        # Basic info
        name = f"{recipient.get('first_name', '')} {recipient.get('last_name', '')}".strip()
        if name:
            parts.append(f"Name: {name}")
        
        if recipient.get('job_title'):
            parts.append(f"Position: {recipient['job_title']}")
        
        if recipient.get('company_domain'):
            parts.append(f"Company: {recipient['company_domain']}")
        
        if recipient.get('industry'):
            parts.append(f"Industry: {recipient['industry']}")
        
        if recipient.get('linkedin_url'):
            parts.append(f"LinkedIn: {recipient['linkedin_url']}")
        
        # Scraped data
        scraped = recipient.get('scraped_data', {})
        
        # LinkedIn data
        linkedin_data = scraped.get('linkedin_data', {})
        if linkedin_data:
            if isinstance(linkedin_data, dict):
                if linkedin_data.get('headline'):
                    parts.append(f"LinkedIn Headline: {linkedin_data['headline']}")
                if linkedin_data.get('summary'):
                    parts.append(f"Profile Summary: {linkedin_data['summary'][:300]}")
                if linkedin_data.get('recent_posts'):
                    parts.append(f"Recent Activity: {str(linkedin_data['recent_posts'])[:200]}")
        
        # Company data
        company_data = scraped.get('company_data', {})
        if company_data:
            if company_data.get('title'):
                parts.append(f"Company Name: {company_data['title']}")
            if company_data.get('description'):
                parts.append(f"Company Description: {company_data['description'][:300]}")
            if company_data.get('content'):
                parts.append(f"Company Details: {company_data['content'][:400]}")
        
        return "\n".join(parts) if parts else "Limited recipient information available"
