import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from app.config import settings
import logging
import asyncio
from typing import List, Dict, Any
import json

logger = logging.getLogger(__name__)

class VertexAIService:
    def __init__(self):
        self.project = settings.GCP_PROJECT
        self.location = settings.GCP_LOCATION
        self.model_name = "gemini-2.5-flash-001" # Or just gemini-2.5-flash if alias works
        self._model = None
        
    def _init_vertex(self):
        """Initialize Vertex AI SDK."""
        # This is safe to call multiple times
        vertexai.init(project=self.project, location=self.location)
        self._model = GenerativeModel(self.model_name)

    async def generate_search_queries(self, profile: Dict[str, Any]) -> List[str]:
        """
        Generate web search queries based on user profile.
        """
        if not self._model:
            self._init_vertex()
            
        prompt = f"""
        Given the following high school student profile, generate 3-5 specific web search queries 
        to find relevant extracurricular opportunities (competitions, internships, research, seminars).
        
        Profile:
        {json.dumps(profile, indent=2)}
        
        Return ONLY a JSON array of strings. Example: ["query 1", "query 2"]
        """
        
        generation_config = GenerationConfig(
            response_mime_type="application/json",
            temperature=0.7
        )
        
        try:
            # Run in executor because Vertex AI SDK is synchronous
            response = await asyncio.to_thread(
                self._model.generate_content,
                prompt,
                generation_config=generation_config
            )
            
            queries = json.loads(response.text)
            if isinstance(queries, list):
                return queries
            return []
            
        except Exception as e:
            logger.error(f"Error generating search queries: {e}")
            return []

    async def extract_event_details(self, html_content: str) -> Dict[str, Any]:
        """
        Extract structured event details from HTML content.
        """
        if not self._model:
            self._init_vertex()

        # Schema for structured output
        extraction_schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "description": {"type": "string"},
                "start_date": {"type": "string", "description": "ISO date format YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "ISO date format YYYY-MM-DD"},
                "host": {"type": "string"},
                "category": {
                    "type": "string", 
                    "enum": ["competition", "seminar", "internship", "online", "summer_program", "research"]
                }
            },
            "required": ["title", "description"]
        }
        
        generation_config = GenerationConfig(
            response_mime_type="application/json",
            response_schema=extraction_schema,
            temperature=0.2 # Low temperature for extraction
        )
        
        prompt = f"""
        Extract event details from the following HTML content. 
        If specific fields are missing, omit them or return null.
        
        HTML Content:
        {html_content[:30000]}  # Truncate to avoid context limit issues, though Gemini 2.5 has 1M context
        """
        
        try:
            response = await asyncio.to_thread(
                self._model.generate_content,
                prompt,
                generation_config=generation_config
            )
            
            return json.loads(response.text)
            
        except Exception as e:
            logger.error(f"Error extracting event details: {e}")
            return {}
