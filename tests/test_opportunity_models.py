import pytest
from app.models.opportunity import OpportunityCard, OpportunityTiming
from datetime import datetime

def test_opportunity_card_defaults():
    card = OpportunityCard(
        title="Test",
        summary="Summary",
        url="http://test.com"
    )
    assert card.id is not None
    assert card.extraction_confidence == 0.0
    assert card.recheck_days == 14
    assert card.timing_type == OpportunityTiming.ONE_TIME

def test_opportunity_card_embedding_text():
    card = OpportunityCard(
        title="Test",
        summary="Summary",
        url="http://test.com",
        category="STEM",
        opportunity_type="Internship",
        tags=["coding", "ai"]
    )
    text = card.to_embedding_text()
    assert "Test" in text
    assert "Summary" in text
    assert "STEM" in text
    assert "Internship" in text
    assert "coding ai" in text
