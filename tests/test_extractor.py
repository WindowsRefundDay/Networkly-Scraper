import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from app.services.extractor import ContentExtractor
from datetime import date

@pytest.fixture
def mock_vertex_ai():
    with patch("app.services.extractor.VertexAIService") as mock:
        yield mock

@pytest.mark.asyncio
async def test_extract_text():
    extractor = ContentExtractor()
    html = """
    <html>
        <head><style>body { color: red; }</style></head>
        <body>
            <script>console.log('hi')</script>
            <h1>Title</h1>
            <p>Content</p>
        </body>
    </html>
    """
    text = extractor.extract_text(html)
    assert "Title Content" in text
    assert "console.log" not in text
    assert "color: red" not in text

@pytest.mark.asyncio
async def test_extract_event(mock_vertex_ai):
    # Setup mock
    mock_service_instance = AsyncMock()
    mock_service_instance.extract_event_details.return_value = {
        "title": "Test Event",
        "start_date": "2026-03-15",
        "end_date": "2026-03-16"
    }
    mock_vertex_ai.return_value = mock_service_instance
    
    extractor = ContentExtractor()
    # Ensure extractor uses the mock instance (init already called)
    extractor.vertex_ai = mock_service_instance
    
    event = await extractor.extract_event("<html>...</html>", "http://example.com")
    
    assert event["title"] == "Test Event"
    assert event["url"] == "http://example.com"
    assert event["start_date"] == date(2026, 3, 15)
    assert event["end_date"] == date(2026, 3, 16)

def test_parse_dates():
    extractor = ContentExtractor()
    start, end = extractor.parse_dates("March 15, 2026", "2026-03-16")
    assert start == date(2026, 3, 15)
    assert end == date(2026, 3, 16)
    
    start, end = extractor.parse_dates(None, "invalid")
    assert start is None
    assert end is None
