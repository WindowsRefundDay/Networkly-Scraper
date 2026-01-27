import pytest
from unittest.mock import MagicMock, patch
from app.services.supabase import SupabaseService

@pytest.fixture
def mock_create_client():
    with patch("app.services.supabase.create_client") as mock:
        yield mock

def test_search_extracurriculars(mock_create_client):
    mock_client_instance = MagicMock()
    mock_create_client.return_value = mock_client_instance
    
    mock_response = MagicMock()
    mock_response.data = [{"id": 1, "title": "Result", "similarity": 0.9}]
    
    mock_client_instance.rpc.return_value.execute.return_value = mock_response
    
    service = SupabaseService()
    results = service.search_extracurriculars([0.1, 0.2], threshold=0.8)
    
    assert len(results) == 1
    assert results[0]["title"] == "Result"
    mock_client_instance.rpc.assert_called_with(
        "match_extracurriculars",
        {
            "query_embedding": [0.1, 0.2],
            "match_threshold": 0.8,
            "match_count": 10
        }
    )

def test_search_mentors(mock_create_client):
    mock_client_instance = MagicMock()
    mock_create_client.return_value = mock_client_instance
    
    mock_response = MagicMock()
    mock_response.data = [{"id": 1, "name": "Dr. Smith", "similarity": 0.85}]
    
    mock_client_instance.rpc.return_value.execute.return_value = mock_response
    
    service = SupabaseService()
    results = service.search_mentors([0.1, 0.2])
    
    assert len(results) == 1
    assert results[0]["name"] == "Dr. Smith"
    mock_client_instance.rpc.assert_called_with(
        "match_mentors",
        {
            "query_embedding": [0.1, 0.2],
            "match_threshold": 0.78,
            "match_count": 10
        }
    )
