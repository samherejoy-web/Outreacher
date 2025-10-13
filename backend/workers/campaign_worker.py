import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from services.scraper_service import ScraperService
from services.email_generator_service import EmailGeneratorService
from services.credit_service import CreditService
from datetime import datetime, timezone
import logging
import os

logger = logging.getLogger(__name__)

def process_campaign(campaign_id: str, db_name: str):
    """Process campaign - scrape profiles and generate emails"""
    try:
        # Run async processing in sync context
        asyncio.run(_process_campaign_async(campaign_id, db_name))
    except Exception as e:
        logger.error(f"Error in campaign worker: {e}")
        raise

async def _process_campaign_async(campaign_id: str, db_name: str):
    """Async campaign processing logic"""
    # Connect to MongoDB
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    try:
        # Get campaign
        campaign = await db.campaigns.find_one({"id": campaign_id})
        if not campaign:
            logger.error(f"Campaign {campaign_id} not found")
            return
        
        # Update campaign status
        await db.campaigns.update_one(
            {"id": campaign_id},
            {"$set": {"status": "processing"}}
        )
        
        # Get recipients
        recipients = await db.recipients.find({"campaign_id": campaign_id}).to_list(1000)
        
        if not recipients:
            await db.campaigns.update_one(
                {"id": campaign_id},
                {"$set": {"status": "completed"}}
            )
            return
        
        # Step 1: Scrape sender profile
        sender_scraped_data = {}
        sender_profile = campaign.get('sender_profile', {})
        
        if sender_profile.get('company_url'):
            company_data = await ScraperService.scrape_website(sender_profile['company_url'])
            sender_scraped_data['company_data'] = company_data
        
        sender_profile['scraped_data'] = sender_scraped_data
        
        # Step 2: Scrape recipient profiles
        linkedin_urls = [r.get('linkedin_url') for r in recipients if r.get('linkedin_url')]
        company_urls = [r.get('company_domain') for r in recipients if r.get('company_domain')]
        
        # Scrape LinkedIn profiles (if available)
        if linkedin_urls:
            linkedin_results = await ScraperService.scrape_linkedin_profiles(linkedin_urls)
            # Map results to recipients (simplified)
            for i, recipient in enumerate(recipients):
                if recipient.get('linkedin_url') and i < len(linkedin_results):
                    if not recipient.get('scraped_data'):
                        recipient['scraped_data'] = {}
                    recipient['scraped_data']['linkedin_data'] = linkedin_results[i]
        
        # Scrape company websites
        if company_urls:
            company_results = await ScraperService.scrape_multiple_websites(company_urls)
            for i, recipient in enumerate(recipients):
                if recipient.get('company_domain') and i < len(company_results):
                    if not recipient.get('scraped_data'):
                        recipient['scraped_data'] = {}
                    recipient['scraped_data']['company_data'] = company_results[i]
        
        # Step 3: Generate emails for each recipient
        total_recipients = len(recipients)
        processed_count = 0
        credits_used = 0
        
        for recipient in recipients:
            try:
                # Generate email
                email_content = await EmailGeneratorService.generate_email(
                    sender_profile=sender_profile,
                    recipient_data=recipient,
                    tone=campaign.get('tone', 'professional'),
                    intent=campaign.get('intent', 'introduction')
                )
                
                # Update recipient with email draft
                await db.recipients.update_one(
                    {"id": recipient['id']},
                    {
                        "$set": {
                            "email_draft": email_content,
                            "scraped_data": recipient.get('scraped_data'),
                            "status": "completed"
                        }
                    }
                )
                
                processed_count += 1
                credits_used += 1  # 1 credit per email
                
                # Update campaign progress
                await db.campaigns.update_one(
                    {"id": campaign_id},
                    {
                        "$set": {
                            "processed_recipients": processed_count,
                            "credits_used": credits_used,
                            "updated_at": datetime.now(timezone.utc).isoformat()
                        }
                    }
                )
                
                # Update job progress if exists
                if campaign.get('job_id'):
                    job = await db.jobs.find_one({"id": campaign['job_id']})
                    if job:
                        progress = int((processed_count / total_recipients) * 100)
                        await db.jobs.update_one(
                            {"id": campaign['job_id']},
                            {
                                "$set": {
                                    "completed_tasks": processed_count,
                                    "progress": progress,
                                    "updated_at": datetime.now(timezone.utc).isoformat()
                                }
                            }
                        )
                
            except Exception as e:
                logger.error(f"Error processing recipient {recipient.get('id')}: {e}")
                await db.recipients.update_one(
                    {"id": recipient['id']},
                    {"$set": {"status": "failed"}}
                )
        
        # Deduct credits from user
        await CreditService.deduct_credits(db, campaign['user_id'], credits_used)
        
        # Mark campaign as completed
        await db.campaigns.update_one(
            {"id": campaign_id},
            {
                "$set": {
                    "status": "completed",
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        # Mark job as finished
        if campaign.get('job_id'):
            await db.jobs.update_one(
                {"id": campaign['job_id']},
                {
                    "$set": {
                        "status": "finished",
                        "progress": 100,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
        
        logger.info(f"Campaign {campaign_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Error processing campaign {campaign_id}: {e}")
        
        # Mark campaign as failed
        await db.campaigns.update_one(
            {"id": campaign_id},
            {"$set": {"status": "failed"}}
        )
        
        # Mark job as failed
        if campaign and campaign.get('job_id'):
            await db.jobs.update_one(
                {"id": campaign['job_id']},
                {"$set": {"status": "failed", "error_message": str(e)}}
            )
        
        raise
    finally:
        client.close()