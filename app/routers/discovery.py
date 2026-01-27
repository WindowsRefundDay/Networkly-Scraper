from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
import json
import asyncio
import logging
from typing import AsyncGenerator

from app.services.vertex_ai import VertexAIService
from app.services.searxng import SearXNGClient
from app.services.scraper import WebScraper
from app.services.extractor import ContentExtractor
from app.services.evaluator import UrlEvaluator
from app.services.supabase import SupabaseService

logger = logging.getLogger(__name__)
router = APIRouter()

async def discovery_generator(query: str) -> AsyncGenerator[str, None]:
    """
    Generator for SSE events.
    """
    # Initialize services
    vertex = VertexAIService()
    searx = SearXNGClient()
    scraper = WebScraper()
    extractor = ContentExtractor()
    evaluator = UrlEvaluator()
    supabase = SupabaseService()
    
    yield f"event: plan\ndata: {json.dumps({'message': 'Generating search strategy...'})}\n\n"
    
    try:
        # 1. Generate Queries
        profile = {"interests": [query]} 
        queries = await vertex.generate_search_queries(profile)
        if query not in queries:
            queries.insert(0, query)
        queries = queries[:3]
        
        yield f"event: plan\ndata: {json.dumps({'queries': queries})}\n\n"
        
        # 2. Search
        yield f"event: search\ndata: {json.dumps({'message': f'Searching for: {query}'})}\n\n"
        
        search_tasks = [searx.search(q, num_results=5) for q in queries]
        results_lists = await asyncio.gather(*search_tasks)
        
        urls = set()
        for results in results_lists:
            for res in results:
                if res.get("url"):
                    urls.add(res["url"])
                    
        # 3. Evaluate URLs
        valid_urls = []
        for url in list(urls)[:15]:
            yield f"event: evaluating\ndata: {json.dumps({'url': url})}\n\n"
            eval_result = await evaluator.evaluate_url(url)
            if eval_result.is_relevant:
                valid_urls.append(url)
            else:
                logger.info(f"Filtered {url}: {eval_result.reason}")
        
        if not valid_urls:
            yield f"event: complete\ndata: {json.dumps({'message': 'No relevant URLs found'})}\n\n"
            return

        # 4. Scrape & Extract
        for url in valid_urls:
            try:
                yield f"event: extracting\ndata: {json.dumps({'url': url})}\n\n"
                
                # Scrape
                try:
                    page = await scraper.scrape_url(url)
                except Exception as e:
                    logger.error(f"Scrape failed for {url}: {e}")
                    continue
                    
                if not page:
                    continue
                    
                # Extract
                card = await extractor.extract(page, url)
                if not card:
                    continue
                
                # Upsert
                opp_id = supabase.upsert_opportunity(card)
                
                # Emit Found
                card_dict = card.model_dump(mode='json')
                card_dict['id'] = opp_id
                
                yield f"event: found\ndata: {json.dumps(card_dict)}\n\n"
                
            except Exception as e:
                logger.error(f"Error processing {url}: {e}")
                
        yield f"event: complete\ndata: {json.dumps({'message': 'Discovery complete'})}\n\n"
        
    except Exception as e:
        logger.error(f"Discovery error: {e}")
        yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

@router.get("/discover/stream")
async def stream_discovery(query: str):
    """
    SSE endpoint for real-time discovery.
    """
    return StreamingResponse(
        discovery_generator(query),
        media_type="text/event-stream"
    )
