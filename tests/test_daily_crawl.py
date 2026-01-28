import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app
from app.routers.jobs import run_daily_crawl

client = TestClient(app)

@pytest.fixture
def mock_background_tasks():
    with patch("fastapi.BackgroundTasks.add_task") as mock:
        yield mock

def test_trigger_daily_crawl(mock_background_tasks):
    response = client.post("/api/v1/jobs/daily-crawl")
    assert response.status_code == 200
    assert response.json()["status"] == "started"
    mock_background_tasks.assert_called()

@pytest.mark.asyncio
async def test_run_daily_crawl_logic():
    with patch("app.routers.jobs.EmbeddingService") as mock_emb, \
         patch("app.routers.jobs.SupabaseService") as mock_supa, \
         patch("app.routers.jobs.SearXNGClient") as mock_searx, \
         patch("app.routers.jobs.WebScraper") as mock_scrape, \
         patch("app.routers.jobs.ContentExtractor") as mock_extract:
        
        mock_supa.return_value.delete_expired_events.return_value = 5
        mock_searx.return_value.search = AsyncMock(return_value=[{"url": "http://test.com"}])
        mock_scrape.return_value.scrape_batch = AsyncMock(return_value=[{"url": "http://test.com", "html": "<html></html>"}])
        
        mock_card = MagicMock()
        mock_card.to_embedding_text.return_value = "Test Event"
        mock_extract.return_value.extract = AsyncMock(return_value=mock_card)
        
        mock_emb.return_value.embed_text = AsyncMock(return_value=[0.1] * 768)
        mock_supa.return_value.upsert_opportunity.return_value = "opp-id"
        
        await run_daily_crawl()
        
        mock_supa.return_value.delete_expired_events.assert_called()
        mock_searx.return_value.search.assert_called()
        mock_scrape.return_value.scrape_batch.assert_called()
        mock_supa.return_value.upsert_opportunity.assert_called()
