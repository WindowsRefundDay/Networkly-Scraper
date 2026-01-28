import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.routers.discovery import discovery_generator

client = TestClient(app)

@pytest.fixture
def mock_services():
    with patch("app.routers.discovery.VertexAIService") as mock_vertex, \
         patch("app.routers.discovery.SearXNGClient") as mock_searx, \
         patch("app.routers.discovery.WebScraper") as mock_scraper, \
         patch("app.routers.discovery.ContentExtractor") as mock_extractor, \
         patch("app.routers.discovery.UrlEvaluator") as mock_evaluator, \
         patch("app.routers.discovery.SupabaseService") as mock_supabase, \
         patch("app.routers.discovery.EmbeddingService") as mock_embedding:
        
        yield {
            "vertex": mock_vertex,
            "searx": mock_searx,
            "scraper": mock_scraper,
            "extractor": mock_extractor,
            "evaluator": mock_evaluator,
            "supabase": mock_supabase,
            "embedding": mock_embedding
        }

@pytest.mark.asyncio
async def test_discovery_generator(mock_services):
    mock_services["vertex"].return_value.generate_search_queries = AsyncMock(return_value=["query1"])
    mock_services["embedding"].return_value.embed_text = AsyncMock(return_value=[0.1] * 768)
    mock_services["supabase"].return_value.search_opportunities.return_value = []
    mock_services["searx"].return_value.search = AsyncMock(return_value=[{"url": "http://test.com"}])
    
    mock_eval_result = MagicMock()
    mock_eval_result.is_relevant = True
    mock_services["evaluator"].return_value.evaluate_url = AsyncMock(return_value=mock_eval_result)
    
    mock_services["scraper"].return_value.scrape_url = AsyncMock(return_value="<html></html>")
    
    mock_card = MagicMock()
    mock_card.model_dump.return_value = {"title": "Test Opp"}
    mock_card.to_embedding_text.return_value = "Test Opp"
    mock_services["extractor"].return_value.extract = AsyncMock(return_value=mock_card)
    
    mock_services["supabase"].return_value.upsert_opportunity.return_value = "opp-id"
    
    events = []
    async for event in discovery_generator("test query"):
        events.append(event)
        
    assert len(events) > 0
    assert any("event: plan" in e for e in events)
    assert any("event: search" in e for e in events)
    assert any("event: found" in e for e in events)
