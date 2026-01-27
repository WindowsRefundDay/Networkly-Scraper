import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.evaluator import UrlEvaluator
from app.models.opportunity import EvaluationResponse

@pytest.fixture
def mock_vertex_ai():
    with patch("app.services.evaluator.VertexAIService") as mock:
        yield mock

@pytest.mark.asyncio
async def test_evaluate_blocked_domain(mock_vertex_ai):
    evaluator = UrlEvaluator()
    result = await evaluator.evaluate_url("https://www.facebook.com/job")
    assert result.is_relevant == False
    assert "Blocked domain" in result.reason

@pytest.mark.asyncio
async def test_evaluate_ignored_extension(mock_vertex_ai):
    evaluator = UrlEvaluator()
    result = await evaluator.evaluate_url("https://example.com/file.pdf")
    assert result.is_relevant == False
    assert "Ignored extension" in result.reason

@pytest.mark.asyncio
async def test_evaluate_no_content(mock_vertex_ai):
    evaluator = UrlEvaluator()
    result = await evaluator.evaluate_url("https://example.com/job")
    assert result.is_relevant == True
    assert result.confidence == 0.5

@pytest.mark.asyncio
async def test_evaluate_ai_pass(mock_vertex_ai):
    evaluator = UrlEvaluator()
    
    mock_response = {
        "is_relevant": True,
        "confidence": 0.9,
        "reason": "Valid opportunity"
    }
    # Mock the instance
    evaluator.vertex_ai.generate_structured = AsyncMock(return_value=mock_response)
    
    result = await evaluator.evaluate_url("https://example.com/job", "Content...")
    
    assert result.is_relevant == True
    assert result.confidence == 0.9
