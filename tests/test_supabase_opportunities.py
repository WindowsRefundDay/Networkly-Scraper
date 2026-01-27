import pytest
from unittest.mock import MagicMock, patch
from app.services.supabase import SupabaseService
from app.models.opportunity import OpportunityCard

@pytest.fixture
def mock_client():
    with patch("app.services.supabase.create_client") as mock:
        yield mock

def test_upsert_opportunity_new(mock_client):
    mock_instance = MagicMock()
    mock_client.return_value = mock_instance
    table_mock = MagicMock()
    mock_instance.table.return_value = table_mock
    
    # 1. Existing check (URL) -> returns empty
    # Mocking the chain: select("id").eq(...).limit(1).execute()
    table_mock.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = []
    
    # 2. Secondary dedupe (Title/Org) -> returns empty
    # Chain: select("id").ilike(...).ilike(...).limit(1).execute()
    table_mock.select.return_value.ilike.return_value.ilike.return_value.limit.return_value.execute.return_value.data = []
    
    # 3. Insert -> returns new ID
    table_mock.insert.return_value.execute.return_value.data = [{"id": "new-uuid"}]
    
    service = SupabaseService()
    card = OpportunityCard(title="New Opp", url="http://test.com", summary="desc")
    
    opp_id = service.upsert_opportunity(card)
    
    assert opp_id == "new-uuid"
    mock_instance.table.assert_any_call("opportunities")

def test_upsert_opportunity_existing(mock_client):
    mock_instance = MagicMock()
    mock_client.return_value = mock_instance
    table_mock = MagicMock()
    mock_instance.table.return_value = table_mock
    
    # Existing check (URL) -> returns ID
    table_mock.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = [{"id": "existing-id"}]
    
    service = SupabaseService()
    card = OpportunityCard(title="Existing Opp", url="http://test.com", summary="desc")
    
    opp_id = service.upsert_opportunity(card)
    
    assert opp_id == "existing-id"
    # Verify update called
    table_mock.update.assert_called()
