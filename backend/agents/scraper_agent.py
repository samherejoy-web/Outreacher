from agents.base_agent import BaseAgent, AgentState
from services.scraper_service import ScraperService
import logging

logger = logging.getLogger(__name__)


class ProfileScraperAgent(BaseAgent):
    """
    Agent responsible for scraping LinkedIn profiles
    """
    
    def __init__(self, db):
        super().__init__("ProfileScraperAgent")
        self.db = db
    
    async def execute(self, state: AgentState) -> AgentState:
        """Scrape LinkedIn profiles for all recipients"""
        try:
            self.validate_input(state, ["recipients", "campaign_id"])
            
            recipients = state.get("recipients", [])
            campaign_id = state.get("campaign_id")
            
            # Extract LinkedIn URLs
            linkedin_urls = []
            recipient_map = {}
            
            for recipient in recipients:
                if recipient.get('linkedin_url'):
                    linkedin_urls.append(recipient['linkedin_url'])
                    recipient_map[recipient['linkedin_url']] = recipient['id']
            
            self.logger.info(f"Scraping {len(linkedin_urls)} LinkedIn profiles")
            
            if linkedin_urls:
                try:
                    # Scrape profiles using BrightData with key pool
                    results = await ScraperService.scrape_linkedin_profiles(self.db, linkedin_urls)
                    
                    # Update state with results
                    state.update("linkedin_scrape_results", results)
                    state.update("linkedin_profile_count", len(linkedin_urls))
                    
                    # Store results in database (optional, don't fail if this fails)
                    for i, url in enumerate(linkedin_urls):
                        recipient_id = recipient_map.get(url)
                        if recipient_id and i < len(results):
                            try:
                                # BrightData returns snapshot_id, not actual data
                                # For now, store the scraping request info
                                scraped_data = {"linkedin_scraping_initiated": True, "linkedin_results": results[i]}
                                await self.db.recipients.update_one(
                                    {"id": recipient_id},
                                    {"$set": {"scraped_data": scraped_data}}
                                )
                            except Exception as e:
                                self.logger.warning(f"Failed to store LinkedIn data for {recipient_id}: {e}")
                except Exception as e:
                    self.logger.warning(f"LinkedIn scraping failed, continuing without scraped data: {e}")
                    state.update("linkedin_scrape_results", [])
                    state.update("linkedin_profile_count", 0)
            else:
                self.logger.info("No LinkedIn URLs to scrape")
                state.update("linkedin_profile_count", 0)
            
            return state
        except Exception as e:
            # Don't fail the entire pipeline for scraping issues
            self.logger.warning(f"ProfileScraperAgent encountered error but continuing: {e}")
            state.update("linkedin_scrape_results", [])
            state.update("linkedin_profile_count", 0)
            return state


class CompanyScraperAgent(BaseAgent):
    """
    Agent responsible for scraping company websites
    """
    
    def __init__(self, db):
        super().__init__("CompanyScraperAgent")
        self.db = db
    
    async def execute(self, state: AgentState) -> AgentState:
        """Scrape company websites for all recipients and sender"""
        try:
            self.validate_input(state, ["recipients", "sender_profile", "campaign_id"])
            
            recipients = state.get("recipients", [])
            sender_profile = state.get("sender_profile", {})
            
            # Scrape sender's company
            sender_company_data = {}
            if sender_profile.get('company_url'):
                try:
                    self.logger.info(f"Scraping sender company: {sender_profile['company_url']}")
                    sender_company_data = await ScraperService.scrape_website(sender_profile['company_url'])
                    state.update("sender_company_data", sender_company_data)
                except Exception as e:
                    self.logger.warning(f"Failed to scrape sender company: {e}")
            
            # Scrape recipient companies
            company_urls = []
            recipient_map = {}
            
            for recipient in recipients:
                if recipient.get('company_domain'):
                    company_urls.append(recipient['company_domain'])
                    recipient_map[recipient['company_domain']] = recipient['id']
            
            self.logger.info(f"Scraping {len(company_urls)} company websites")
            
            if company_urls:
                try:
                    results = await ScraperService.scrape_multiple_websites(company_urls)
                    
                    state.update("company_scrape_results", results)
                    state.update("company_count", len(company_urls))
                    
                    # Store results in database
                    for i, url in enumerate(company_urls):
                        recipient_id = recipient_map.get(url)
                        if recipient_id and i < len(results):
                            try:
                                # Get existing scraped_data or initialize
                                existing_recipient = await self.db.recipients.find_one({"id": recipient_id})
                                scraped_data = existing_recipient.get("scraped_data", {}) if existing_recipient else {}
                                if scraped_data is None:
                                    scraped_data = {}
                                scraped_data["company_scraping_initiated"] = True
                                scraped_data["company_results"] = results[i]
                                
                                await self.db.recipients.update_one(
                                    {"id": recipient_id},
                                    {"$set": {"scraped_data": scraped_data}}
                                )
                            except Exception as e:
                                self.logger.warning(f"Failed to store company data for {recipient_id}: {e}")
                except Exception as e:
                    self.logger.warning(f"Company scraping failed, continuing without scraped data: {e}")
                    state.update("company_scrape_results", [])
                    state.update("company_count", 0)
            else:
                self.logger.info("No company URLs to scrape")
                state.update("company_count", 0)
            
            return state
        except Exception as e:
            # Don't fail the entire pipeline for scraping issues
            self.logger.warning(f"CompanyScraperAgent encountered error but continuing: {e}")
            state.update("company_scrape_results", [])
            state.update("company_count", 0)
            return state
