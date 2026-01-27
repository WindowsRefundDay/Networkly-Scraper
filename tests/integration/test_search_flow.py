import pytest
from unittest.mock import AsyncMock

def test_search_sufficient_db_results(client, mock_external_services):
    mocks = mock_external_services["search"]
    
    # Setup mocks
    mocks["embedding"].return_value.embed_text = AsyncMock(return_value=[0.1])
    
    # 5 results > threshold of 5
    db_results = [{"id": i, "title": f"Event {i}"} for i in range(5)]
    mocks["supabase"].return_value.search_extracurriculars.return_value = db_results
    
    response = client.post("/api/v1/search", json={"query": "test"})
    
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "database"
    assert len(data["results"]) == 5
    
    # Verify live search NOT triggered
    mocks["vertex"].return_value.generate_search_queries.assert_not_called()

def test_search_insufficient_db_results(client, mock_external_services):
    mocks = mock_external_services["search"]
    
    # Setup mocks
    mocks["embedding"].return_value.embed_text = AsyncMock(return_value=[0.1])
    
    # Only 2 DB results
    db_results = [{"id": 1, "title": "DB Event"}]
    mocks["supabase"].return_value.search_extracurriculars.return_value = db_results
    
    # Live search mocks
    mocks["vertex"].return_value.generate_search_queries = AsyncMock(return_value=["query1"])
    mocks["searxng"].return_value.search = AsyncMock(return_value=[{"url": "http://new.com", "title": "New"}])
    mocks["scraper"].return_value.scrape_batch = AsyncMock(return_value=[{"url": "http://new.com", "html": "<html></html>"}])
    mocks["extractor"].return_value.extract_event = AsyncMock(return_value={"title": "New Event", "description": "desc"})
    mocks["supabase"].return_value.upsert_extracurricular.return_value = {"id": 2, "title": "New Event"}
    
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
    mocks["vertex"].return_value.generate_search_queries.assert_called()
    mocks["scraper"].return_value.scrape_batch.assert_called()
