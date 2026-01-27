from fastapi import APIRouter, HTTPException, BackgroundTasks, Header
from pydantic import BaseModel
import logging
import asyncio
from typing import List, Dict, Any
from app.services.embeddings import EmbeddingService
from app.services.supabase import SupabaseService
from app.services.vertex_ai import VertexAIService
from app.services.searxng import SearXNGClient
from app.services.scraper import WebScraper
from app.services.extractor import ContentExtractor

logger = logging.getLogger(__name__)
router = APIRouter()

class JobResponse(BaseModel):
    status: str
    processed: int = 0
    inserted: int = 0
    updated: int = 0
    deleted: int = 0

# Query templates for daily crawl
CRAWL_CATEGORIES = [
    "high school STEM competitions 2026",
    "summer programs for high school students 2026",
    "online coding workshops for high schoolers",
    "youth leadership conferences 2026",
    "high school research internships remote",
    "art and design competitions for students",
    "robotics competitions high school 2026",
    "hackathons for high school students",
    "writing contests for teens 2026",
    "math olympiad high school preparation"
]

@router.post("/jobs/daily-crawl", response_model=JobResponse)
async def trigger_daily_crawl(
    background_tasks: BackgroundTasks,
    authorization: str | None = Header(None)
):
    """
    Daily crawl job triggered by Cloud Scheduler.
    """
    if authorization:
        logger.info("Daily crawl triggered with authorization header")
    else:
        logger.warning("Daily crawl triggered without authorization header")

    background_tasks.add_task(run_daily_crawl)
    return JobResponse(status="started")

async def run_daily_crawl():
    logger.info("Starting daily crawl job")
    
    embeddings_service = EmbeddingService()
    supabase_service = SupabaseService()
    searxng_client = SearXNGClient()
    scraper = WebScraper()
    extractor = ContentExtractor()
    
    stats = {"processed": 0, "inserted": 0, "updated": 0, "deleted": 0}
    
    try:
        deleted_count = supabase_service.delete_expired_events()
        stats["deleted"] = deleted_count
        logger.info(f"Deleted {deleted_count} expired events")
        
        for category_query in CRAWL_CATEGORIES:
            logger.info(f"Processing category: {category_query}")
            
            search_results = await searxng_client.search(category_query, num_results=20)
            
            urls = [res["url"] for res in search_results if res.get("url")]
            unique_urls = list(set(urls))
            
            if not unique_urls:
                continue
                
            scraped_pages = await scraper.scrape_batch(unique_urls, max_concurrent=5)
            
            stats["processed"] += len(scraped_pages)
            
            for page in scraped_pages:
                try:
                    html = page.get("html")
                    url = page.get("url")
                    if not html:
                        continue
                        
                    event_data = await extractor.extract_event(html, url)
                    if not event_data or not event_data.get("title"):
                        continue
                        
                    text_to_embed = f"{event_data.get('title')} {event_data.get('description', '')}"
                    embedding = await embeddings_service.embed_text(text_to_embed)
                    event_data["embedding"] = embedding
                    event_data["category"] = category_query
                    
                    result = supabase_service.upsert_extracurricular(event_data)
                    if result:
                        stats["inserted"] += 1 
                        
                except Exception as e:
                    logger.error(f"Error processing crawl page {page.get('url')}: {e}")
                    
        logger.info(f"Daily crawl completed. Stats: {stats}")
        
    except Exception as e:
        logger.error(f"Daily crawl failed: {e}")
