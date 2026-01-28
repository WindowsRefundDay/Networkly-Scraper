import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.routers.jobs import run_daily_crawl

def test_trigger_daily_crawl_endpoint(client, mock_external_services):
    with patch("fastapi.BackgroundTasks.add_task") as mock_add_task:
        response = client.post("/api/v1/jobs/daily-crawl")
        assert response.status_code == 200
        assert response.json()["status"] == "started"
        mock_add_task.assert_called()

@pytest.mark.asyncio
async def test_run_daily_crawl_integration(mock_external_services):
    mocks = mock_external_services["jobs"]
    
    mocks["supabase"].return_value.delete_expired_events.return_value = 10
    
    mocks["searxng"].return_value.search = AsyncMock(return_value=[
        {"url": "http://example.com/1"},
        {"url": "http://example.com/2"}
    ])
    
    mocks["scraper"].return_value.scrape_batch = AsyncMock(return_value=[
        {"url": "http://example.com/1", "html": "<html>1</html>"},
        {"url": "http://example.com/2", "html": "<html>2</html>"}
    ])
    
    mock_card = MagicMock()
    mock_card.to_embedding_text.return_value = "Test Event"
    mocks["extractor"].return_value.extract = AsyncMock(return_value=mock_card)
    
    mocks["embedding"].return_value.embed_text = AsyncMock(return_value=[0.1] * 768)
    mocks["supabase"].return_value.upsert_opportunity.return_value = "opp-id-1"
    
    await run_daily_crawl()
    
    mocks["supabase"].return_value.upsert_opportunity.assert_called()
    assert mocks["supabase"].return_value.upsert_opportunity.call_count >= 2
