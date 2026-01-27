import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from app.services.searxng import SearXNGClient
import httpx

@pytest.fixture
def mock_httpx_client():
    with patch("httpx.AsyncClient") as mock:
        yield mock

@pytest.mark.asyncio
async def test_search_success(mock_httpx_client):
    """Test successful search."""
    client = SearXNGClient()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "results": [
            {"title": "Result 1", "url": "http://example.com/1", "content": "Snippet 1"},
            {"title": "Result 2", "url": "http://example.com/2", "content": "Snippet 2"}
        ]
    }
    
    # The client instance needs to be an AsyncMock or have async methods
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_response
    mock_client_instance.__aenter__.return_value = mock_client_instance
    mock_client_instance.__aexit__.return_value = None
    
    mock_httpx_client.return_value = mock_client_instance
    
    results = await client.search("test query")
    
    assert len(results) == 2
    assert results[0]["title"] == "Result 1"
    assert results[0]["url"] == "http://example.com/1"

@pytest.mark.asyncio
async def test_search_rate_limit(mock_httpx_client):
    """Test rate limit handling."""
    client = SearXNGClient()
    
    # First call 429, second call 200
    mock_response_429 = MagicMock()
    mock_response_429.status_code = 429
    
    mock_response_200 = MagicMock()
    mock_response_200.status_code = 200
    mock_response_200.json.return_value = {"results": []}
    
    mock_client_instance = AsyncMock()
    # Side effect for get: return 429 first, then 200
    # Since it's AsyncMock, side_effect can be a list of return values
    mock_client_instance.get.side_effect = [mock_response_429, mock_response_200]
    mock_client_instance.__aenter__.return_value = mock_client_instance
    mock_client_instance.__aexit__.return_value = None
    
    mock_httpx_client.return_value = mock_client_instance
    
    # Mock sleep to speed up test
    with patch("asyncio.sleep", return_value=None):
        results = await client.search("test query")
    
    assert len(results) == 0
    # Should have called get at least twice
    assert mock_client_instance.get.call_count == 2
