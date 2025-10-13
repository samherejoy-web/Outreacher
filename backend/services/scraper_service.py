import requests
import asyncio
from typing import Dict, Any, List, Optional
from bs4 import BeautifulSoup
from config import config
import logging

logger = logging.getLogger(__name__)

class ScraperService:
    """Service for web scraping operations (Single Responsibility Principle)"""
    
    @staticmethod
    async def scrape_linkedin_profiles(urls: List[str]) -> List[Dict[str, Any]]:
        """Scrape LinkedIn profiles using BrightData API"""
        try:
            headers = {
                "Authorization": f"Bearer {config.BRIGHTDATA_API_KEY}",
                "Content-Type": "application/json",
            }
            params = {
                "dataset_id": config.BRIGHTDATA_DATASET_ID,
                "include_errors": "true",
            }
            data = [{"url": url} for url in urls if url]
            
            if not data:
                return []
            
            # Make async request to BrightData
            response = await asyncio.to_thread(
                requests.post,
                config.BRIGHTDATA_API_URL,
                headers=headers,
                params=params,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"LinkedIn scraping initiated: {result}")
                return result
            else:
                logger.error(f"LinkedIn scraping failed: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Error scraping LinkedIn profiles: {e}")
            return []
    
    @staticmethod
    async def scrape_website(url: str) -> Dict[str, Any]:
        """Scrape website content"""
        try:
            if not url:
                return {"url": url, "success": False, "error": "Empty URL"}
            
            # Ensure URL has protocol
            if not url.startswith(('http://', 'https://')):
                url = f"https://{url}"
            
            response = await asyncio.to_thread(
                requests.get,
                url,
                timeout=15,
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Extract key information
                title = soup.find('title')
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                
                # Extract text content (limit to first 2000 chars)
                text_content = soup.get_text(separator=' ', strip=True)[:2000]
                
                return {
                    "url": url,
                    "success": True,
                    "title": title.string if title else "",
                    "description": meta_desc.get('content', '') if meta_desc else "",
                    "content": text_content
                }
            else:
                return {
                    "url": url,
                    "success": False,
                    "error": f"Status code: {response.status_code}"
                }
        except Exception as e:
            logger.error(f"Error scraping website {url}: {e}")
            return {
                "url": url,
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    async def scrape_multiple_websites(urls: List[str]) -> List[Dict[str, Any]]:
        """Scrape multiple websites concurrently"""
        tasks = [ScraperService.scrape_website(url) for url in urls if url]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Scraping exception: {result}")
                processed_results.append({"success": False, "error": str(result)})
            else:
                processed_results.append(result)
        
        return processed_results
    
    @staticmethod
    def extract_company_info(scraped_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract company information from scraped data"""
        return {
            "company_name": scraped_data.get('title', '').split('|')[0].strip(),
            "description": scraped_data.get('description', ''),
            "content_summary": scraped_data.get('content', '')[:500]
        }