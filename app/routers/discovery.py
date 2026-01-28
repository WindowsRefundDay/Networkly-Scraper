from fastapi import APIRouter, Request, Query
from fastapi.responses import StreamingResponse
import json
import asyncio
import logging
from typing import AsyncGenerator, Optional
from pydantic import BaseModel

from app.services.vertex_ai import VertexAIService
from app.services.searxng import SearXNGClient
from app.services.scraper import WebScraper
from app.services.extractor import ContentExtractor
from app.services.evaluator import UrlEvaluator
from app.services.supabase import SupabaseService
from app.services.embeddings import EmbeddingService

logger = logging.getLogger(__name__)
router = APIRouter()

class EvaluateRequest(BaseModel):
    url: str

@router.post("/api/v1/evaluate")
async def evaluate_url(request: EvaluateRequest):
    """Evaluate a URL for relevance."""
    evaluator = UrlEvaluator()
    result = await evaluator.evaluate_url(request.url)
    return result

async def discovery_generator(query: str, user_profile_id: Optional[str] = None) -> AsyncGenerator[str, None]:
    """
    Generator for SSE events with structured layer updates.
    """
    # Initialize services
    vertex = VertexAIService()
    searx = SearXNGClient()
    scraper = WebScraper()
    extractor = ContentExtractor()
    evaluator = UrlEvaluator()
    supabase = SupabaseService()
    embedding_service = EmbeddingService()
    
    found_urls: set[str] = set()
    
    # LAYER 1: Query Generation
    yield f"event: layer_start\ndata: {json.dumps({'layer': 'query_generation', 'message': 'Analyzing request...'})}\n\n"
    yield f"event: plan\ndata: {json.dumps({'message': 'Generating search strategy...'})}\n\n"
    
    try:
        # 1. Generate Queries
        profile = {"interests": [query]}
        if user_profile_id:
            user_profile = supabase.get_user_profile(user_profile_id)
            if user_profile:
                profile = user_profile
                if "interests" not in profile:
                    profile["interests"] = []
                if isinstance(profile["interests"], list):
                     if query not in profile["interests"]:
                        profile["interests"].append(query)
        
        queries = await vertex.generate_search_queries(profile)
        if query not in queries:
            queries.insert(0, query)
        queries = queries[:3]
        
        yield f"event: plan\ndata: {json.dumps({'queries': queries})}\n\n"
        yield f"event: layer_complete\ndata: {json.dumps({'layer': 'query_generation', 'items': queries})}\n\n"
        
        # LAYER 1.5: Database Search (DB-first)
        yield f"event: layer_start\ndata: {json.dumps({'layer': 'database_search', 'message': 'Searching local database...'})}\n\n"
        
        query_embedding = await embedding_service.embed_text(query)
        db_results = []
        high_quality_count = 0
        
        if query_embedding:
            db_results = supabase.search_opportunities(query_embedding, threshold=0.80, limit=10)
            
            for result in db_results:
                if result.get("url"):
                    found_urls.add(result["url"])
                similarity = result.get("similarity", 0)
                if similarity > 0.85:
                    high_quality_count += 1
                yield f"event: opportunity_found\ndata: {json.dumps(result)}\n\n"
        
        yield f"event: layer_complete\ndata: {json.dumps({'layer': 'database_search', 'items': [r.get('id') for r in db_results]})}\n\n"
        
        if high_quality_count >= 5:
            yield f"event: complete\ndata: {json.dumps({'message': 'Found sufficient results in database', 'count': len(db_results), 'source': 'database'})}\n\n"
            return
        
        # LAYER 2: Web Search
        yield f"event: layer_start\ndata: {json.dumps({'layer': 'web_search', 'message': 'Searching web...'})}\n\n"
        yield f"event: search\ndata: {json.dumps({'message': f'Searching for: {query}'})}\n\n"
        
        # Emit progress for each query
        for q in queries:
            yield f"event: layer_progress\ndata: {json.dumps({'layer': 'web_search', 'item': q, 'status': 'running'})}\n\n"

        search_tasks = [searx.search(q, num_results=5) for q in queries]
        results_lists = await asyncio.gather(*search_tasks)
        
        urls = set()
        for i, results in enumerate(results_lists):
            yield f"event: layer_progress\ndata: {json.dumps({'layer': 'web_search', 'item': queries[i], 'status': 'complete'})}\n\n"
            for res in results:
                url = res.get("url")
                if url and url not in found_urls:
                    urls.add(url)
                    
        # LAYER 3: Semantic Filter (Evaluation)
        yield f"event: layer_complete\ndata: {json.dumps({'layer': 'web_search', 'items': [str(u) for u in urls]})}\n\n"
        yield f"event: layer_start\ndata: {json.dumps({'layer': 'semantic_filter', 'message': 'Evaluating relevance...'})}\n\n"
        
        valid_urls = []
        unique_urls = list(urls)[:15]
        
        for url in unique_urls:
            yield f"event: evaluating\ndata: {json.dumps({'url': url})}\n\n"
            yield f"event: layer_progress\ndata: {json.dumps({'layer': 'semantic_filter', 'item': url, 'status': 'running'})}\n\n"
            
            eval_result = await evaluator.evaluate_url(url)
            
            status = 'failed'
            if eval_result.is_relevant:
                valid_urls.append(url)
                status = 'complete'
            else:
                logger.info(f"Filtered {url}: {eval_result.reason}")
            
            yield f"event: layer_progress\ndata: {json.dumps({'layer': 'semantic_filter', 'item': url, 'status': status})}\n\n"
        
        if not valid_urls:
            yield f"event: complete\ndata: {json.dumps({'message': 'No relevant URLs found'})}\n\n"
            return

        # LAYER 4 & 5: Parallel Crawl & AI Extraction
        yield f"event: layer_start\ndata: {json.dumps({'layer': 'parallel_crawl', 'message': 'Scraping content...'})}\n\n"
        yield f"event: layer_start\ndata: {json.dumps({'layer': 'ai_extraction', 'message': 'Extracting data...'})}\n\n"
        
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
                
                embedding = await embedding_service.embed_text(card.to_embedding_text())
                opp_id = supabase.upsert_opportunity(card, embedding=embedding)
                
                # Emit Found (Structured + Legacy)
                card_dict = card.model_dump(mode='json')
                card_dict['id'] = opp_id
                
                yield f"event: opportunity_found\ndata: {json.dumps(card_dict)}\n\n"
                yield f"event: found\ndata: {json.dumps(card_dict)}\n\n"
                
            except Exception as e:
                logger.error(f"Error processing {url}: {e}")
                
        yield f"event: complete\ndata: {json.dumps({'message': 'Discovery complete', 'count': len(valid_urls)})}\n\n"
        
    except Exception as e:
        logger.error(f"Discovery error: {e}")
        yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

@router.get("/discover/stream")
async def stream_discovery(query: str, userProfileId: Optional[str] = None):
    """
    SSE endpoint for real-time discovery.
    """
    return StreamingResponse(
        discovery_generator(query, userProfileId),
        media_type="text/event-stream"
    )
