import httpx
import logging
import asyncio
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
from app.config import settings

logger = logging.getLogger(__name__)

class SearXNGClient:
    def __init__(self):
        self.base_url = settings.SEARXNG_URL.rstrip("/")
        self.max_retries = 3
        self.timeout = httpx.Timeout(
            connect=5.0,
            read=30.0,
            write=5.0,
            pool=10.0
        )
        # Random user agent or specific bot agent
        self.headers = {
            "User-Agent": "Networkly-Bot/1.0 (+http://networkly.app)"
        }

    async def search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """
        Perform a search query on SearXNG.
        """
        if not query.strip():
            return []

        url = f"{self.base_url}/search"
        params = {
            "q": query,
            "format": "json",
            "categories": "general",
            "engines": "google,bing,duckduckgo",
            "language": "en",
            "safesearch": "0" 
        }

        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, params=params, headers=self.headers)
                    
                    if response.status_code == 403:
                        logger.error("SearXNG JSON format disabled or forbidden.")
                        # This is a configuration error, don't retry
                        return []
                    
                    if response.status_code == 429:
                        if attempt < self.max_retries - 1:
                            wait_time = 2 ** attempt
                            logger.warning(f"SearXNG rate limited. Retrying in {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            logger.error("SearXNG rate limit exceeded after retries.")
                            return []
                    
                    response.raise_for_status()
                    data = response.json()
                    
                    return self._parse_results(data, num_results)

            except httpx.TimeoutException:
                if attempt < self.max_retries - 1:
                    logger.warning(f"SearXNG timeout. Retrying {attempt+1}/{self.max_retries}...")
                    await asyncio.sleep(2 ** attempt)
                else:
                    logger.error("SearXNG request timed out.")
            except Exception as e:
                logger.error(f"SearXNG search error: {e}")
                break
                
        return []

    def _parse_results(self, data: Dict[str, Any], num_results: int) -> List[Dict[str, Any]]:
        raw_results = data.get("results", [])
        parsed_results = []
        
        for item in raw_results:
            title = item.get("title")
            url = item.get("url")
            content = item.get("content", "")
            
            if not title or not url:
                continue
                
            # Basic validation
            try:
                parsed_url = urlparse(url)
                if not parsed_url.scheme or not parsed_url.netloc:
                    continue
            except:
                continue
                
            parsed_results.append({
                "title": title,
                "url": url,
                "snippet": content,
                "source": "searxng"
            })
            
            if len(parsed_results) >= num_results:
                break
                
        return parsed_results
