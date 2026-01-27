import httpx
import logging
import asyncio
from typing import List, Dict, Optional, Set, Any
import random
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class WebScraper:
    def __init__(self):
        self.max_concurrent = 10
        self.semaphore = asyncio.Semaphore(self.max_concurrent)
        self.timeout = httpx.Timeout(
            connect=10.0,
            read=30.0,
            write=10.0,
            pool=30.0
        )
        self.limits = httpx.Limits(max_connections=100, max_keepalive_connections=20)
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        
        # Domain rate limiting
        self.domain_locks: Dict[str, asyncio.Lock] = {}
        self.domain_locks_lock = asyncio.Lock() # Lock for the dict itself

    def _get_random_header(self) -> Dict[str, str]:
        return {
            "User-Agent": random.choice(self.user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    async def _get_domain_lock(self, url: str) -> asyncio.Lock:
        try:
            domain = urlparse(url).netloc
        except:
            domain = "unknown"
            
        async with self.domain_locks_lock:
            if domain not in self.domain_locks:
                self.domain_locks[domain] = asyncio.Lock()
            return self.domain_locks[domain]

    async def scrape_url(self, url: str) -> str:
        """
        Fetch a single URL with rate limiting and retries.
        """
        for attempt in range(1, 4):
            try:
                # Determine domain lock outside the attempt loop? 
                # Actually, we want to hold lock only during the request
                domain_lock = await self._get_domain_lock(url)
                
                async with self.semaphore:
                    async with domain_lock:
                        await asyncio.sleep(random.uniform(0.5, 1.5))
                        
                        async with httpx.AsyncClient(timeout=self.timeout, limits=self.limits, follow_redirects=True) as client:
                            try:
                                response = await client.get(url, headers=self._get_random_header())
                            except httpx.TimeoutException:
                                logger.warning(f"Timeout scraping {url}, attempt {attempt}")
                                continue
                            
                            if response.status_code == 429:
                                retry_after = int(response.headers.get("Retry-After", 5))
                                logger.warning(f"Rate limited on {url}, retrying after {retry_after}s")
                                # We must release the lock while waiting! 
                                # But we are inside the 'async with domain_lock' block.
                                # If we sleep here, we hold the lock. 
                                # That's actually fine for 429 - we don't want others hitting the domain anyway.
                                await asyncio.sleep(retry_after)
                                continue
                                
                            response.raise_for_status()
                            
                            text = response.text
                            if "Please enable JavaScript" in text or "<noscript>" in text and len(text) < 1000:
                                logger.info(f"JS detected for {url}, attempting fallback (not implemented in MVP)")
                                pass
                                
                            return text
                            
            except Exception as e:
                logger.error(f"Error scraping {url} attempt {attempt}: {e}")
                if attempt == 3:
                    raise e
                    
        raise Exception(f"Max retries reached for {url}")

    async def scrape_batch(self, urls: List[str], max_concurrent: int = 10) -> List[Dict[str, Any]]:
        """
        Scrape a batch of URLs concurrently.
        """
        tasks = [self.scrape_url_safe(url) for url in urls]
        results = await asyncio.gather(*tasks)
        return [r for r in results if r is not None]

    async def scrape_url_safe(self, url: str) -> Optional[Dict[str, Any]]:
        """Wrapper to return None on failure instead of raising."""
        try:
            html = await self.scrape_url(url)
            return {"url": url, "html": html}
        except:
            return None
