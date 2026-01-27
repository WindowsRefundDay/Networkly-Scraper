import pytest
from unittest.mock import MagicMock, patch
from app.services.vertex_ai import VertexAIService
import json

@pytest.fixture
def mock_vertexai():
    with patch("app.services.vertex_ai.vertexai") as mock:
        yield mock

@pytest.fixture
def mock_generative_model():
    with patch("app.services.vertex_ai.GenerativeModel") as mock:
        yield mock

@pytest.mark.asyncio
async def test_generate_search_queries(mock_vertexai, mock_generative_model):
    """Test generating search queries with mocked Vertex AI."""
    service = VertexAIService()
    
    # Mock model response
    mock_model_instance = MagicMock()
    mock_response = MagicMock()
    mock_response.text = json.dumps(["query 1", "query 2"])
    mock_model_instance.generate_content.return_value = mock_response
    mock_generative_model.return_value = mock_model_instance
    
    profile = {"interests": ["coding"], "location": "New York"}
    queries = await service.generate_search_queries(profile)
    
    assert len(queries) == 2
    assert queries[0] == "query 1"
    mock_model_instance.generate_content.assert_called_once()

@pytest.mark.asyncio
async def test_extract_event_details(mock_vertexai, mock_generative_model):
    """Test extracting event details with mocked Vertex AI."""
    service = VertexAIService()
    
    # Mock model response
    mock_model_instance = MagicMock()
    mock_response = MagicMock()
    mock_data = {
        "title": "Test Event",
        "description": "A great event",
        "category": "competition"
    }
    mock_response.text = json.dumps(mock_data)
    mock_model_instance.generate_content.return_value = mock_response
    mock_generative_model.return_value = mock_model_instance
    
    html = "<html><body><h1>Test Event</h1></body></html>"
    details = await service.extract_event_details(html)
    
    assert details["title"] == "Test Event"
    assert details["category"] == "competition"
    mock_model_instance.generate_content.assert_called_once()
