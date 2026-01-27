import pytest
from unittest.mock import MagicMock, patch
from app.services.embeddings import EmbeddingService

@pytest.fixture
def mock_embedding_model():
    with patch("app.services.embeddings.TextEmbeddingModel") as mock:
        yield mock

@pytest.mark.asyncio
async def test_embed_batch(mock_embedding_model):
    """Test batch embedding generation."""
    service = EmbeddingService()
    
    # Mock model instance
    mock_model_instance = MagicMock()
    
    # Mock embeddings response
    # Create mock embedding objects
    mock_emb1 = MagicMock()
    mock_emb1.values = [0.1, 0.2, 0.3]
    mock_emb2 = MagicMock()
    mock_emb2.values = [0.4, 0.5, 0.6]
    
    mock_model_instance.get_embeddings.return_value = [mock_emb1, mock_emb2]
    mock_embedding_model.from_pretrained.return_value = mock_model_instance
    
    texts = ["text 1", "text 2"]
    embeddings = await service.embed_batch(texts)
    
    assert len(embeddings) == 2
    assert embeddings[0] == [0.1, 0.2, 0.3]
    assert embeddings[1] == [0.4, 0.5, 0.6]
    mock_model_instance.get_embeddings.assert_called_once()

@pytest.mark.asyncio
async def test_embed_text(mock_embedding_model):
    """Test single text embedding."""
    service = EmbeddingService()
    
    # Mock model instance
    mock_model_instance = MagicMock()
    mock_emb = MagicMock()
    mock_emb.values = [0.1, 0.2, 0.3]
    
    mock_model_instance.get_embeddings.return_value = [mock_emb]
    mock_embedding_model.from_pretrained.return_value = mock_model_instance
    
    embedding = await service.embed_text("test")
    
    assert embedding == [0.1, 0.2, 0.3]
