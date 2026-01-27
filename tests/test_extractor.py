import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.extractor import ContentExtractor
from app.models.opportunity import OpportunityCard, ContentType

@pytest.fixture
def mock_vertex_ai():
    with patch("app.services.extractor.VertexAIService") as mock:
        yield mock

@pytest.mark.asyncio
async def test_is_likely_guide(mock_vertex_ai):
    extractor = ContentExtractor()
    
    # Guide content
    guide = "Ultimate Guide to Internships\n" + "\n- Tip 1" * 10
    assert extractor._is_likely_guide(guide) == True
    
    # Opportunity content
    opp = "Application for Summer Internship 2026. Apply by March 1st."
    assert extractor._is_likely_guide(opp) == False

@pytest.mark.asyncio
async def test_truncate_content(mock_vertex_ai):
    extractor = ContentExtractor()
    content = "Start\n" + "Filler\n" * 1000 + "Deadline: March 1st\n" + "Filler\n" * 1000 + "End"
    
    truncated = extractor._truncate_content(content, max_length=500)
    # Length check is loose because we append highlights and tail
    assert "Start" in truncated
    assert "End" in truncated
    assert "Deadline" in truncated

@pytest.mark.asyncio
async def test_extract_success(mock_vertex_ai):
    extractor = ContentExtractor()
    
    mock_response = {
        "valid": True,
        "title": "Test Opp",
        "content_type": "opportunity",
        "deadline": "2026-03-01",
        "confidence": 0.9
    }
    # Mock the instance created inside __init__
    extractor.vertex_ai.generate_structured = AsyncMock(return_value=mock_response)
    
    card = await extractor.extract("content " * 20, "http://test.com")
    
    assert card is not None
    assert card.title == "Test Opp"
    assert card.content_type == ContentType.OPPORTUNITY
    assert card.deadline is not None
    assert card.deadline.year == 2026

@pytest.mark.asyncio
async def test_extract_invalid(mock_vertex_ai):
    extractor = ContentExtractor()
    
    mock_response = {
        "valid": False,
        "reason": "Not an opportunity"
    }
    extractor.vertex_ai.generate_structured = AsyncMock(return_value=mock_response)
    
    card = await extractor.extract("content " * 20, "http://test.com")
    assert card is None
