import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from app.services.scraper import WebScraper
import httpx

@pytest.fixture
def mock_httpx_client():
    with patch("httpx.AsyncClient") as mock:
        yield mock

@pytest.mark.asyncio
async def test_scrape_url_success(mock_httpx_client):
    """Test successful scraping."""
    scraper = WebScraper()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "<html>content</html>"
    
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_response
    mock_client_instance.__aenter__.return_value = mock_client_instance
    mock_client_instance.__aexit__.return_value = None
    
    mock_httpx_client.return_value = mock_client_instance
    
    # Mock sleep to speed up
    with patch("asyncio.sleep", return_value=None):
        html = await scraper.scrape_url("http://example.com")
    
    assert html == "<html>content</html>"

@pytest.mark.asyncio
async def test_scrape_rate_limit(mock_httpx_client):
    """Test retry on rate limit."""
    scraper = WebScraper()
    
    mock_response_429 = MagicMock()
    mock_response_429.status_code = 429
    mock_response_429.headers = {"Retry-After": "1"}
    
    mock_response_200 = MagicMock()
    mock_response_200.status_code = 200
    mock_response_200.text = "<html>content</html>"
    
    mock_client_instance = AsyncMock()
    mock_client_instance.get.side_effect = [mock_response_429, mock_response_200]
    mock_client_instance.__aenter__.return_value = mock_client_instance
    mock_client_instance.__aexit__.return_value = None
    
    mock_httpx_client.return_value = mock_client_instance
    
    with patch("asyncio.sleep", return_value=None):
        html = await scraper.scrape_url("http://example.com")
    
    assert html == "<html>content</html>"
    assert mock_client_instance.get.call_count == 2

@pytest.mark.asyncio
async def test_scrape_batch(mock_httpx_client):
    """Test batch scraping."""
    scraper = WebScraper()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "<html>content</html>"
    
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_response
    mock_client_instance.__aenter__.return_value = mock_client_instance
    mock_client_instance.__aexit__.return_value = None
    
    mock_httpx_client.return_value = mock_client_instance
    
    with patch("asyncio.sleep", return_value=None):
        results = await scraper.scrape_batch(["http://example.com/1", "http://example.com/2"])
    
    assert len(results) == 2
    assert results[0]["url"] == "http://example.com/1"
    assert results[1]["url"] == "http://example.com/2"
