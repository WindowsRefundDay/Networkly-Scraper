import logging
import re
from typing import Optional, Dict, Any
from app.services.vertex_ai import VertexAIService
from app.models.opportunity import EvaluationResponse

logger = logging.getLogger(__name__)

class UrlEvaluator:
    def __init__(self):
        self.vertex_ai = VertexAIService()
        self.blocked_domains = [
            "facebook.com", "instagram.com", "twitter.com", "linkedin.com", "tiktok.com",
            "reddit.com", "quora.com", "youtube.com", "pinterest.com",
            "amazon.com", "ebay.com", "netflix.com", "login.", "signin.",
        ]
        self.ignored_extensions = [
            ".pdf", ".jpg", ".png", ".gif", ".mp4", ".zip", ".doc", ".docx", ".ppt", ".pptx", ".xml", ".json"
        ]

    async def evaluate_url(self, url: str, content_preview: str = "") -> EvaluationResponse:
        """
        Evaluate if a URL is worth processing.
        1. Rule-based check
        2. AI-based check (if rule-based passes and content provided)
        """
        # 1. Rule-based
        url_lower = url.lower()
        for domain in self.blocked_domains:
            if domain in url_lower:
                return EvaluationResponse(is_relevant=False, confidence=1.0, reason=f"Blocked domain: {domain}")
                
        for ext in self.ignored_extensions:
            if url_lower.endswith(ext):
                return EvaluationResponse(is_relevant=False, confidence=1.0, reason=f"Ignored extension: {ext}")

        # 2. AI Check
        if not content_preview:
            return EvaluationResponse(is_relevant=True, confidence=0.5, reason="Passed rule check (no content)")
            
        prompt = f"""
        Evaluate if this webpage content describes a specific opportunity for high school students 
        (internship, research, competition, program, scholarship).
        
        Rules:
        - Must be for high school students (or include high school eligibility)
        - Must be a specific program, not a general list or advice article
        - Ignore social media, login pages, and generic homepages
        
        Content Preview:
        {content_preview[:2000]}
        """
        
        try:
            result = await self.vertex_ai.generate_structured(
                prompt=prompt, 
                schema=EvaluationResponse
            )
            # Ensure Pydantic model is returned
            if isinstance(result, dict):
                return EvaluationResponse(**result)
            return result
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            return EvaluationResponse(is_relevant=True, confidence=0.1, reason="Evaluation failed, proceeding cautiously")
