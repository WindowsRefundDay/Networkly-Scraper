"""
Content extraction service using Vertex AI (Gemini).
Ported from ec-scraper with enhancements.
"""
import logging
import re
import asyncio
from typing import Dict, Any, Optional, List, Union
from datetime import datetime, timedelta
from dateutil import parser

from app.services.vertex_ai import VertexAIService
from app.models.opportunity import (
    OpportunityCard,
    ExtractionResponse,
    OpportunityTiming,
    OpportunityCategory,
    OpportunityType,
    ContentType,
    LocationType,
)

logger = logging.getLogger(__name__)

# [PROMPTS FROM SALVAGE ANALYSIS]
EXTRACTION_PROMPT = """You are an expert at extracting information about opportunities for high school students.
Current date: {current_date}

Given the following webpage content, extract structured information about the opportunity.

VALIDATION RULES (Set valid=false only if):
- Ranking article/listicle (e.g. "Top 10 Internships")
- General directory/aggregator
- Forum discussion (Reddit/Quora)
- Guide/Advice article
- News/Blog without specific program details
- Graduate/PhD only (not High School)
- 404/Error page

ACCEPTABLE CONTENT (Set valid=true):
- Program landing pages
- University outreach
- Scholarship applications
- Competition homepages
- "About" pages for orgs

EXTRACTION INSTRUCTIONS:
1. Classify content_type (opportunity, guide, article).
2. Extract MAIN opportunity.
3. DATE EXTRACTION IS CRITICAL. Look for "Apply by", "Deadline:", "Program dates", "Summer 2026".
   - deadline: YYYY-MM-DD
   - start_date: YYYY-MM-DD
   - end_date: YYYY-MM-DD
4. Check if expired (dates in past). Set appears_expired=true.
5. TIMING CLASSIFICATION: one-time, annual, recurring, rolling, ongoing, seasonal.
6. Grade levels: infer from "High School" -> [9,10,11,12].
7. Confidence: 0.9+ (full details), 0.7 (good), <0.5 (incomplete).

WEBPAGE CONTENT:
---
{content}
---"""

LIST_PAGE_EXTRACTION_PROMPT = """You are an expert at extracting information about HIGH SCHOOL opportunities from list pages.
Current date: {current_date}

This page lists MULTIPLE opportunities. Extract up to 7 distinct, high-quality opportunities suitable for high school students.

SELECTION:
- Specific program names/orgs
- Prioritize deadlines/app info
- Skip generic advice

For EACH opportunity, extract:
- title, organization, summary
- category, opportunity_type
- deadline (YYYY-MM-DD)
- url (direct link if available)
- location_type, grade_levels

Return JSON with "is_list_page": true and "opportunities": [...].

WEBPAGE CONTENT:
---
{content}
---"""

class ContentExtractor:
    def __init__(self):
        self.vertex_ai = VertexAIService()

    def _truncate_content(self, content: str, max_length: int = 10000) -> str:
        """Keep relevant sections while trimming."""
        if len(content) <= max_length:
            return content
        
        # Simple truncation strategy from ec-scraper
        head = content[:5000]
        tail = content[-3000:]
        
        keywords = ["deadline", "apply", "application", "eligibility", "requirements", 
                   "dates", "timeline", "program", "scholarship", "start date"]
        
        highlights = []
        for line in content.splitlines():
            if any(k in line.lower() for k in keywords):
                highlights.append(line.strip())
        
        mid = "\n".join(highlights[:50]) # Limit highlights
        
        return f"{head}\n\n...[extracted highlights]...\n{mid}\n\n...[tail]...\n{tail}"

    def _is_likely_guide(self, content: str) -> bool:
        """Heuristic to skip guides/listicles."""
        preview = content[:2000].lower()
        signals = 0
        phrases = ["ultimate guide", "how to", "best ", "top ", "list of", "ranking"]
        if any(p in preview for p in phrases): signals += 1
        if "table of contents" in preview: signals += 1
        if preview.count("\n- ") >= 8: signals += 1
        return signals >= 2

    async def extract(self, content: str, url: str, source_url: Optional[str] = None) -> Optional[OpportunityCard]:
        """
        Extract opportunity from content. Returns None if invalid or error.
        """
        if not content or len(content) < 100:
            return None
            
        if self._is_likely_guide(content):
            logger.info(f"Skipping guide/listicle: {url}")
            return None

        truncated = self._truncate_content(content)
        current_date = datetime.utcnow().strftime("%B %d, %Y")
        prompt = EXTRACTION_PROMPT.format(current_date=current_date, content=truncated)

        try:
            data = await self.vertex_ai.generate_structured(
                prompt=prompt,
                schema=ExtractionResponse
            )
            
            if not data.get("valid", True):
                logger.info(f"Invalid opportunity: {data.get('reason')}")
                return None
                
            # Build OpportunityCard
            return self._build_card(data, url, source_url)
            
        except Exception as e:
            logger.error(f"Extraction failed for {url}: {e}")
            return None

    def _build_card(self, data: Dict[str, Any], url: str, source_url: Optional[str]) -> OpportunityCard:
        """Convert dictionary to OpportunityCard model."""
        # Handle enums safely
        try:
            cat = OpportunityCategory(data.get("category"))
        except:
            cat = OpportunityCategory.OTHER
            
        try:
            ctype = ContentType(data.get("content_type", "opportunity"))
        except:
            ctype = ContentType.OPPORTUNITY

        try:
            otype = OpportunityType(data.get("opportunity_type", "Other"))
        except:
            otype = OpportunityType.OTHER
            
        try:
            ltype = LocationType(data.get("location_type", "Online"))
        except:
            ltype = LocationType.ONLINE
            
        try:
            ttype = OpportunityTiming(data.get("timing_type", "one-time"))
        except:
            ttype = OpportunityTiming.ONE_TIME

        # Dates
        deadline = self._parse_date(data.get("deadline"))
        start = self._parse_date(data.get("start_date"))
        end = self._parse_date(data.get("end_date"))
        
        # Expiration logic
        is_expired = data.get("appears_expired", False)
        next_cycle = None
        now = datetime.utcnow()
        
        if ttype in [OpportunityTiming.ANNUAL, OpportunityTiming.RECURRING, OpportunityTiming.SEASONAL]:
            if deadline and deadline < now:
                is_expired = True
                next_cycle = deadline.replace(year=deadline.year + 1)
        elif ttype == OpportunityTiming.ONE_TIME:
            if deadline and deadline < now:
                is_expired = True
        
        return OpportunityCard(
            url=url,
            source_url=source_url,
            title=data.get("title") or "Unknown",
            summary=data.get("summary") or "",
            organization=data.get("organization"),
            content_type=ctype,
            category=cat,
            suggested_category=data.get("suggested_category"),
            opportunity_type=otype,
            tags=data.get("tags") or [],
            grade_levels=data.get("grade_levels") or [],
            location_type=ltype,
            location=data.get("location"),
            deadline=deadline,
            start_date=start,
            end_date=end,
            cost=data.get("cost"),
            time_commitment=data.get("time_commitment"),
            requirements=data.get("requirements"),
            prizes=data.get("prizes"),
            contact_email=data.get("contact_email"),
            application_url=data.get("application_url"),
            extraction_confidence=data.get("confidence", 0.5),
            recheck_days=data.get("recheck_days", 14),
            timing_type=ttype,
            is_expired=is_expired,
            next_cycle_expected=next_cycle
        )

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        if not date_str: return None
        try:
            return datetime.fromisoformat(date_str)
        except:
            try:
                return parser.parse(date_str)
            except:
                return None

    async def extract_event(self, html: str, url: str) -> Dict[str, Any]:
        """
        Compatibility wrapper for existing search pipeline.
        Returns dictionary matching old schema.
        """
        card = await self.extract(html, url)
        if not card:
            return {}
            
        # Map back to old schema expected by search.py
        return {
            "title": card.title,
            "description": card.summary,
            "start_date": card.start_date,
            "end_date": card.end_date,
            "host": card.organization,
            "category": card.category.value.lower(), # Approximate mapping
            "url": card.url,
            # Add new fields if search.py is updated to use them
            "opportunity_card": card # Pass full object for newer consumers
        }
