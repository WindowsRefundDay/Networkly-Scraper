import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture
def mock_services():
    with patch("app.routers.search.EmbeddingService") as mock_emb, \
         patch("app.routers.search.SupabaseService") as mock_supa, \
         patch("app.routers.search.VertexAIService") as mock_vertex, \
         patch("app.routers.search.SearXNGClient") as mock_searx, \
         patch("app.routers.search.WebScraper") as mock_scrape, \
         patch("app.routers.search.ContentExtractor") as mock_extract:
        
        yield {
            "embedding": mock_emb,
            "supabase": mock_supa,
            "vertex": mock_vertex,
            "searxng": mock_searx,
            "scraper": mock_scrape,
            "extractor": mock_extract
        }

def test_search_sufficient_db_results(mock_services):
    # Setup mocks
    mock_services["embedding"].return_value.embed_text = AsyncMock(return_value=[0.1])
    
    # 5 results > threshold of 5
    db_results = [{"id": i, "title": f"Event {i}"} for i in range(5)]
    mock_services["supabase"].return_value.search_extracurriculars.return_value = db_results
    
    response = client.post("/api/v1/search", json={"query": "test"})
    
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "database"
    assert len(data["results"]) == 5
    
    # Verify live search NOT triggered
    mock_services["vertex"].return_value.generate_search_queries.assert_not_called()

def test_search_insufficient_db_results(mock_services):
    # Setup mocks
    mock_services["embedding"].return_value.embed_text = AsyncMock(return_value=[0.1])
    
    # Only 2 DB results
    db_results = [{"id": 1, "title": "DB Event"}]
    mock_services["supabase"].return_value.search_extracurriculars.return_value = db_results
    
    # Live search mocks
    mock_services["vertex"].return_value.generate_search_queries = AsyncMock(return_value=["query1"])
    mock_services["searxng"].return_value.search = AsyncMock(return_value=[{"url": "http://new.com", "title": "New"}])
    mock_services["scraper"].return_value.scrape_batch = AsyncMock(return_value=[{"url": "http://new.com", "html": "<html></html>"}])
    mock_services["extractor"].return_value.extract_event = AsyncMock(return_value={"title": "New Event", "description": "desc"})
    mock_services["supabase"].return_value.upsert_extracurricular.return_value = {"id": 2, "title": "New Event"}
    
    response = client.post("/api/v1/search", json={"query": "test"})
    
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "live_search"
    
    # Should include both DB and new results
    assert len(data["results"]) >= 2
    titles = [r["title"] for r in data["results"]]
    assert "DB Event" in titles
    assert "New Event" in titles
    
    # Verify flow
    mock_services["vertex"].return_value.generate_search_queries.assert_called()
    mock_services["scraper"].return_value.scrape_batch.assert_called()
