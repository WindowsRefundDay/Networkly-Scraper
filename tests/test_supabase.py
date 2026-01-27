import pytest
from unittest.mock import MagicMock, patch
from app.services.supabase import SupabaseService
from datetime import date

@pytest.fixture
def mock_create_client():
    with patch("app.services.supabase.create_client") as mock:
        yield mock

def test_upsert_extracurricular(mock_create_client):
    mock_client_instance = MagicMock()
    mock_create_client.return_value = mock_client_instance
    
    mock_response = MagicMock()
    mock_response.data = [{"id": 1, "title": "Test"}]
    
    mock_client_instance.table.return_value.upsert.return_value.execute.return_value = mock_response
    
    service = SupabaseService()
    result = service.upsert_extracurricular({"title": "Test"})
    
    assert result["id"] == 1
    mock_client_instance.table.assert_called_with("extracurriculars")

def test_upsert_batch(mock_create_client):
    mock_client_instance = MagicMock()
    mock_create_client.return_value = mock_client_instance
    
    mock_response = MagicMock()
    mock_response.data = [{"id": 1}, {"id": 2}]
    
    mock_client_instance.table.return_value.upsert.return_value.execute.return_value = mock_response
    
    service = SupabaseService()
    results = service.upsert_batch([{"title": "1"}, {"title": "2"}])
    
    assert len(results) == 2
    mock_client_instance.table.assert_called_with("extracurriculars")

def test_delete_expired_events(mock_create_client):
    mock_client_instance = MagicMock()
    mock_create_client.return_value = mock_client_instance
    
    mock_response = MagicMock()
    mock_response.data = [{"id": 1}]
    
    mock_client_instance.table.return_value.delete.return_value.lt.return_value.execute.return_value = mock_response
    
    service = SupabaseService()
    count = service.delete_expired_events()
    
    assert count == 1
    mock_client_instance.table.assert_called_with("extracurriculars")
    # Verify lt called with today's date
    args, _ = mock_client_instance.table().delete().lt.call_args
    assert args[0] == "end_date"
    assert args[1] == date.today().isoformat()
