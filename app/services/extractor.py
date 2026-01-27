from bs4 import BeautifulSoup
import logging
from typing import Dict, Any, Tuple, Optional
from datetime import date, datetime
from dateutil import parser
from app.services.vertex_ai import VertexAIService

logger = logging.getLogger(__name__)

class ContentExtractor:
    def __init__(self):
        self.vertex_ai = VertexAIService()

    def extract_text(self, html: str) -> str:
        """
        Extract clean text from HTML, removing scripts, styles, etc.
        """
        if not html:
            return ""
            
        try:
            soup = BeautifulSoup(html, "lxml")
            
            # Remove unwanted tags
            for script in soup(["script", "style", "nav", "footer", "header", "noscript", "iframe"]):
                script.decompose()
                
            # Get text
            text = soup.get_text(separator=" ", strip=True)
            return text
        except Exception as e:
            logger.error(f"Error extracting text from HTML: {e}")
            return ""

    async def extract_event(self, html: str, url: str) -> Dict[str, Any]:
        """
        Extract full event details using LLM.
        """
        clean_text = self.extract_text(html)
        
        # Truncate if necessary (Gemini context is large but let's be safe/efficient)
        truncated_text = clean_text[:30000]
        
        event_data = await self.vertex_ai.extract_event_details(truncated_text)
        
        start_date, end_date = self.parse_dates(event_data.get("start_date"), event_data.get("end_date"))
        
        if start_date:
            event_data["start_date"] = start_date
        if end_date:
            event_data["end_date"] = end_date
            
        event_data["url"] = url
        
        return event_data

    def parse_dates(self, start_str: Optional[str], end_str: Optional[str]) -> Tuple[Optional[date], Optional[date]]:
        """
        Parse date strings into date objects.
        """
        start_date = self._parse_single_date(start_str)
        end_date = self._parse_single_date(end_str)
        
        # Logic check: end_date shouldn't be before start_date
        if start_date and end_date and end_date < start_date:
            # Swap or just keep start? Let's assume start is correct
            pass
            
        return start_date, end_date

    def _parse_single_date(self, date_str: Optional[str]) -> Optional[date]:
        if not date_str:
            return None
        try:
            # Use dateutil parser
            dt = parser.parse(date_str)
            return dt.date()
        except:
            return None
