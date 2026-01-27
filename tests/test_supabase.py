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
    
    # Mock tables
    opp_table = MagicMock()
    extra_table = MagicMock()
    
    def table_side_effect(name):
        if name == "opportunities":
            return opp_table
        return extra_table
    
    mock_client_instance.table.side_effect = table_side_effect
    
    # Mock update response (opportunities)
    mock_update_res = MagicMock()
    mock_update_res.data = [{"id": 1}]
    # Chain: update().eq().lt().in_().execute()
    opp_table.update.return_value.eq.return_value.lt.return_value.in_.return_value.execute.return_value = mock_update_res
    
    # Mock delete response (extracurriculars)
    mock_delete_res = MagicMock()
    mock_delete_res.data = [{"id": 2}]
    # Chain: delete().lt().execute()
    extra_table.delete.return_value.lt.return_value.execute.return_value = mock_delete_res
    
    service = SupabaseService()
    count = service.delete_expired_events()
    
    # Count only includes archived opportunities from new table
    assert count == 1
    mock_client_instance.table.assert_any_call("opportunities")
    mock_client_instance.table.assert_any_call("extracurriculars")
