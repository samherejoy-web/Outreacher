from typing import Dict, Any, List, Optional
import asyncio
from config import config
from models import ApiKeyType
from services.key_pool_service import KeyPoolService
import logging
import json

logger = logging.getLogger(__name__)

class EmailGeneratorService:
    """Service for AI-powered email generation (Single Responsibility Principle)"""
    
    @staticmethod
    async def generate_email(
        db,
        sender_profile: Dict[str, Any],
        recipient_data: Dict[str, Any],
        tone: str,
        intent: str,
        max_retries: int = 3
    ) -> Dict[str, str]:
        """
        Generate personalized cold email using Groq API with key pool and automatic failover
        
        Returns:
            Dict with 'subject' and 'body' keys
        """
        # Try with multiple keys from pool
        for attempt in range(max_retries):
            try:
                # Get next available key from pool
                key_doc = await KeyPoolService.get_next_key(db, ApiKeyType.GROQ)
                
                if not key_doc:
                    logger.error("No Groq keys available in pool")
                    # Fallback to config if pool is empty
                    if config.GROQ_API_KEY:
                        logger.warning("Falling back to config GROQ_API_KEY")
                        return await EmailGeneratorService._generate_with_key(
                            config.GROQ_API_KEY,
                            sender_profile,
                            recipient_data,
                            tone,
                            intent,
                            None,
                            db
                        )
                    return {"subject": "Personalized Outreach", "body": ""}
                
                api_key = key_doc['api_key']
                key_id = key_doc['id']
                
                logger.info(f"Attempting email generation with Groq key {key_id} (attempt {attempt + 1}/{max_retries})")
                
                # Attempt generation with this key
                result = await EmailGeneratorService._generate_with_key(
                    api_key,
                    sender_profile,
                    recipient_data,
                    tone,
                    intent,
                    key_id,
                    db
                )
                
                if result and result.get('subject'):
                    logger.info(f"Email generation successful with key {key_id}")
                    return result
                
                # If failed, mark key and try next one
                await KeyPoolService.mark_key_failed(db, key_id)
                logger.warning(f"Groq key {key_id} failed, trying next key...")
                
            except Exception as e:
                logger.error(f"Error in generation attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    return {"subject": "Personalized Outreach", "body": ""}
        
        logger.error("All Groq generation attempts failed")
        return {"subject": "Personalized Outreach", "body": ""}
    
    @staticmethod
    async def _generate_with_key(
        api_key: str,
        sender_profile: Dict[str, Any],
        recipient_data: Dict[str, Any],
        tone: str,
        intent: str,
        key_id: Optional[str],
        db
    ) -> Dict[str, str]:
        """Internal method to generate email with a specific API key"""
        try:
            # Import Groq client
            from groq import AsyncGroq
            
            client = AsyncGroq(api_key=api_key)
            
            # Build context from scraped data
            sender_context = EmailGeneratorService._build_sender_context(sender_profile)
            recipient_context = EmailGeneratorService._build_recipient_context(recipient_data)
            
            # Create prompt
            prompt = f"""You are an expert cold email writer. Generate a hyper-personalized cold email based on the following information:

SENDER PROFILE:
{sender_context}

RECIPIENT PROFILE:
{recipient_context}

TONE: {tone}
INTENT: {intent}

Guidelines:
1. Keep it concise (150-200 words)
2. Use the recipient's name and personalize based on their profile
3. Reference specific details from their company or recent posts
4. Make it conversational and natural
5. Include a clear call-to-action
6. Don't use generic templates
7. Make the subject line compelling

Format:
Subject: [subject line]

[email body]

Generate the email now:"""
            
            # Call Groq API
            response = await client.chat.completions.create(
                model=config.GROQ_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert cold email writer who creates highly personalized outreach emails."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            email_content = response.choices[0].message.content
            
            # Parse subject and body
            subject, body = EmailGeneratorService._parse_email_content(email_content)
            
            return {
                "subject": subject,
                "body": body,
                "full_content": email_content
            }
            
        except Exception as e:
            logger.error(f"Error generating email: {e}")
            return {
                "subject": "Error generating subject",
                "body": f"Error generating email: {str(e)}",
                "full_content": f"Error: {str(e)}"
            }
    
    @staticmethod
    def _parse_email_content(content: str) -> tuple:
        """Parse email content to extract subject and body"""
        try:
            lines = content.strip().split('\n')
            subject = ""
            body_lines = []
            
            for i, line in enumerate(lines):
                if line.strip().lower().startswith('subject:'):
                    subject = line.split(':', 1)[1].strip()
                elif subject and line.strip():  # After subject is found, rest is body
                    body_lines.append(line)
                elif not subject and i > 0:  # If no subject found, everything is body
                    body_lines.append(line)
            
            body = '\n'.join(body_lines).strip()
            
            # If no subject was extracted, use first line or default
            if not subject:
                if body_lines:
                    subject = body_lines[0][:100]
                    body = '\n'.join(body_lines[1:]).strip()
                else:
                    subject = "Your personalized email"
            
            return subject, body
            
        except Exception as e:
            logger.error(f"Error parsing email content: {e}")
            return "Personalized Outreach", content
    
    @staticmethod
    def _build_sender_context(sender_profile: Dict[str, Any]) -> str:
        """Build sender context from profile data"""
        context_parts = []
        
        if sender_profile.get('company_url'):
            context_parts.append(f"Company Website: {sender_profile['company_url']}")
        
        if sender_profile.get('linkedin_url'):
            context_parts.append(f"LinkedIn: {sender_profile['linkedin_url']}")
        
        if sender_profile.get('text_input'):
            context_parts.append(f"Additional Info: {sender_profile['text_input']}")
        
        if sender_profile.get('scraped_data'):
            data = sender_profile['scraped_data']
            if isinstance(data, dict):
                if data.get('title'):
                    context_parts.append(f"Company: {data['title']}")
                if data.get('description'):
                    context_parts.append(f"Description: {data['description']}")
        
        return "\n".join(context_parts) if context_parts else "No sender information available"
    
    @staticmethod
    def _build_recipient_context(recipient_data: Dict[str, Any]) -> str:
        """Build recipient context from scraped data"""
        context_parts = []
        
        # Basic info
        name = f"{recipient_data.get('first_name', '')} {recipient_data.get('last_name', '')}".strip()
        if name:
            context_parts.append(f"Name: {name}")
        
        if recipient_data.get('job_title'):
            context_parts.append(f"Job Title: {recipient_data['job_title']}")
        
        if recipient_data.get('company_domain'):
            context_parts.append(f"Company: {recipient_data['company_domain']}")
        
        if recipient_data.get('industry'):
            context_parts.append(f"Industry: {recipient_data['industry']}")
        
        # Scraped data
        if recipient_data.get('scraped_data'):
            scraped = recipient_data['scraped_data']
            if isinstance(scraped, dict):
                if scraped.get('linkedin_data'):
                    context_parts.append(f"LinkedIn Info: {json.dumps(scraped['linkedin_data'])[:300]}")
                if scraped.get('company_data'):
                    context_parts.append(f"Company Info: {json.dumps(scraped['company_data'])[:300]}")
        
        return "\n".join(context_parts) if context_parts else "No recipient information available"
    
    @staticmethod
    async def generate_multiple_emails(
        sender_profile: Dict[str, Any],
        recipients: List[Dict[str, Any]],
        tone: str,
        intent: str
    ) -> List[Dict[str, Any]]:
        """Generate emails for multiple recipients concurrently"""
        tasks = [
            EmailGeneratorService.generate_email(sender_profile, recipient, tone, intent)
            for recipient in recipients
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Pair results with recipients
        output = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                output.append({
                    "recipient_id": recipients[i].get('id'),
                    "email_draft": None,
                    "error": str(result)
                })
            else:
                output.append({
                    "recipient_id": recipients[i].get('id'),
                    "email_draft": result,
                    "error": None
                })
        
        return output