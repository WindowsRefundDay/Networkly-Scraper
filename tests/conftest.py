import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_external_services():
    """Mock all external services for integration tests."""
    with patch("app.routers.search.EmbeddingService") as mock_emb_search, \
         patch("app.routers.search.SupabaseService") as mock_supa_search, \
         patch("app.routers.search.VertexAIService") as mock_vertex_search, \
         patch("app.routers.search.SearXNGClient") as mock_searx_search, \
         patch("app.routers.search.WebScraper") as mock_scrape_search, \
         patch("app.routers.search.ContentExtractor") as mock_extract_search, \
         patch("app.routers.jobs.EmbeddingService") as mock_emb_job, \
         patch("app.routers.jobs.SupabaseService") as mock_supa_job, \
         patch("app.routers.jobs.SearXNGClient") as mock_searx_job, \
         patch("app.routers.jobs.WebScraper") as mock_scrape_job, \
         patch("app.routers.jobs.ContentExtractor") as mock_extract_job:
        
        yield {
            "search": {
                "embedding": mock_emb_search,
                "supabase": mock_supa_search,
                "vertex": mock_vertex_search,
                "searxng": mock_searx_search,
                "scraper": mock_scrape_search,
                "extractor": mock_extract_search
            },
            "jobs": {
                "embedding": mock_emb_job,
                "supabase": mock_supa_job,
                "searxng": mock_searx_job,
                "scraper": mock_scrape_job,
                "extractor": mock_extract_job
            }
        }
