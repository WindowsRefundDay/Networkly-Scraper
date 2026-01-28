import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from app.config import settings
import logging
import asyncio
from typing import List, Dict, Any, Optional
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
        if self.project and self.location:
            vertexai.init(project=self.project, location=self.location)
            self._model = GenerativeModel(self.model_name)
        else:
            logger.warning("GCP Project or Location missing. Vertex AI will not work.")

    async def generate_search_queries(self, profile: Dict[str, Any]) -> List[str]:
        """
        Generate web search queries based on user profile.
        """
        if not self._model:
            self._init_vertex()
            
        if not self._model:
             return []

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
            
        if not self._model:
            return {}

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

    async def generate_structured(
        self, 
        prompt: str, 
        schema: Any, 
        config: Optional[GenerationConfig] = None
    ) -> Dict[str, Any]:
        """
        Generate structured output using Gemini.
        """
        if not self._model:
            self._init_vertex()
            
        if not self._model:
            raise RuntimeError("Vertex AI model not initialized")
            
        # Convert Pydantic model to JSON schema if needed
        response_schema = schema
        if hasattr(schema, "model_json_schema"):
            response_schema = schema.model_json_schema()
        elif hasattr(schema, "schema"):
            response_schema = schema.schema()
            
        # Merge config settings
        # Default settings if no config provided
        temperature = 0.1
        max_output_tokens = 4096
        
        if config:
            # Try to read attributes if they exist on the config object
            # GenerationConfig is a Pydantic model in recent versions or a specialized object
            if hasattr(config, 'temperature'):
                temperature = getattr(config, 'temperature', 0.1)
            if hasattr(config, 'max_output_tokens'):
                max_output_tokens = getattr(config, 'max_output_tokens', 4096)
        
        final_config = GenerationConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            candidate_count=1
        )

        try:
            response = await asyncio.to_thread(
                self._model.generate_content,
                prompt,
                generation_config=final_config
            )
            
            return json.loads(response.text)
            
        except Exception as e:
            logger.error(f"Error generating structured content: {e}")
            raise
