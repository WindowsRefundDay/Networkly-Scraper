from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import asyncio
from app.services.embeddings import EmbeddingService
from app.services.supabase import SupabaseService
from app.services.vertex_ai import VertexAIService
from app.services.searxng import SearXNGClient
from app.services.scraper import WebScraper
from app.services.extractor import ContentExtractor

logger = logging.getLogger(__name__)
router = APIRouter()

class SearchRequest(BaseModel):
    query: str
    profile: Optional[Dict[str, Any]] = None
    limit: int = 10

class SearchResult(BaseModel):
    results: List[Dict[str, Any]]
    source: str
    count: int

@router.post("/search", response_model=SearchResult)
async def search_opportunities(request: SearchRequest, background_tasks: BackgroundTasks):
    """
    On-demand search pipeline.
    """
    try:
        # Initialize services
        # In a real app, these should be dependencies injected via Depends
        embeddings_service = EmbeddingService()
        supabase_service = SupabaseService()
        vertex_ai_service = VertexAIService()
        searxng_client = SearXNGClient()
        scraper = WebScraper()
        extractor = ContentExtractor()

        # 1. Embed query
        query_embedding = await embeddings_service.embed_text(request.query)
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")

        # 2. Search Database
        db_results = supabase_service.search_extracurriculars(
            query_embedding, 
            threshold=0.78, 
            limit=request.limit
        )

        # 3. Check sufficiency
        if len(db_results) >= 5:
            return SearchResult(
                results=db_results,
                source="database",
                count=len(db_results)
            )

        logger.info(f"Insufficient DB results ({len(db_results)}), triggering live search for '{request.query}'")

        # 4. Live Discovery Pipeline
        
        # a. Generate search queries
        profile = request.profile or {"interests": [request.query]}
        search_queries = await vertex_ai_service.generate_search_queries(profile)
        # Add original query if not present
        if request.query not in search_queries:
            search_queries.insert(0, request.query)
        
        # Limit to top 3 queries to save time
        search_queries = search_queries[:3]
        
        # b. Search SearXNG (parallel)
        search_tasks = [searxng_client.search(q, num_results=5) for q in search_queries]
        search_results_lists = await asyncio.gather(*search_tasks)
        
        # Flatten and deduplicate URLs
        unique_urls = set()
        urls_to_scrape = []
        for results in search_results_lists:
            for res in results:
                url = res.get("url")
                if url and url not in unique_urls:
                    unique_urls.add(url)
                    urls_to_scrape.append(url)
        
        # Limit scraping to top 10 to fit in 30s window
        urls_to_scrape = urls_to_scrape[:10]
        
        # c. Scrape pages (parallel)
        scraped_pages = await scraper.scrape_batch(urls_to_scrape, max_concurrent=10)
        
        # d. Extract & Process (parallel)
        async def process_page(page_data):
            try:
                html = page_data.get("html")
                url = page_data.get("url")
                if not html:
                    return None
                
                event_data = await extractor.extract_event(html, url)
                if not event_data or not event_data.get("title"):
                    return None
                
                text_to_embed = f"{event_data.get('title')} {event_data.get('description', '')}"
                embedding = await embeddings_service.embed_text(text_to_embed)
                event_data["embedding"] = embedding
                
                saved_event = supabase_service.upsert_extracurricular(event_data)
                return saved_event
            except Exception as e:
                logger.error(f"Error processing page {page_data.get('url')}: {e}")
                return None

        process_tasks = [process_page(page) for page in scraped_pages]
        new_events = await asyncio.gather(*process_tasks)
        valid_new_events = [e for e in new_events if e]
        
        combined_results = db_results + valid_new_events
        seen_ids = set()
        unique_results = []
        for res in combined_results:
            if res.get("id") not in seen_ids:
                seen_ids.add(res.get("id"))
                unique_results.append(res)
                
        return SearchResult(
            results=unique_results[:request.limit],
            source="live_search",
            count=len(unique_results)
        )

    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
