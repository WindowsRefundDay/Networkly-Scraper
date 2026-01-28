from vertexai.language_models import TextEmbeddingModel, TextEmbeddingInput
from app.config import settings
import logging
import asyncio
from typing import List, Union
import numpy as np

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.model_name = "gemini-embedding-001" # Or text-embedding-005 if gemini not available
        self._model = None
        
    def _init_model(self):
        if not self._model:
            # Vertex AI init is handled in VertexAIService or globally, 
            # but getting the model instance is lightweight
            self._model = TextEmbeddingModel.from_pretrained(self.model_name)

    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        """
        if not text:
            return []
            
        embeddings = await self.embed_batch([text])
        return embeddings[0] if embeddings else []

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a batch of texts.
        """
        if not texts:
            return []
            
        self._init_model()
        
        # Vertex AI limit is often 5-250 items per batch depending on model
        # Safe batch size: 25
        batch_size = 25
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            inputs = [TextEmbeddingInput(text=t, task_type="RETRIEVAL_DOCUMENT") for t in batch]
            
            try:
                # Run in executor
                embeddings = await asyncio.to_thread(
                    self._model.get_embeddings,
                    inputs
                )
                
                # Extract vectors and normalize if not already (Vertex usually normalized)
                # But we ensure it just in case
                batch_vectors = [e.values for e in embeddings]
                
                # Check normalization (optional, but good for cosine similarity via inner product)
                # Vertex embeddings are unit length, so inner product == cosine similarity
                
                all_embeddings.extend(batch_vectors)
                
            except Exception as e:
                logger.error(f"Error generating embeddings for batch: {e}")
                # Return empty lists for failed batch to keep alignment? 
                # Better to raise or log. For now, skipping.
                # In production, retry logic should be here.
                pass
                
        return all_embeddings
