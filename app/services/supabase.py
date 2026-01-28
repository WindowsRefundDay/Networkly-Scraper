from supabase import create_client, Client
from app.config import settings
import logging
from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
import uuid
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

from app.models.opportunity import OpportunityCard

logger = logging.getLogger(__name__)

class SupabaseService:
    def __init__(self):
        # Support both old config and new standard env var names
        self.url = settings.SUPABASE_URL
        # Access key safely, might be SUPABASE_KEY or SUPABASE_SERVICE_ROLE_KEY in future config
        self.key = getattr(settings, 'SUPABASE_SERVICE_ROLE_KEY', None) or settings.SUPABASE_KEY
        
        if self.url and self.key:
            self.client: Client = create_client(self.url, self.key)
        else:
            logger.warning("Supabase credentials missing. SupabaseService will fail.")
            self.client = None

    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Fetch user profile by ID."""
        if not self.client: return {}
        try:
            response = self.client.table("profiles").select("*").eq("id", user_id).single().execute()
            data = response.data
            if data and isinstance(data, dict):
                return data
            return {}
        except Exception as e:
            logger.warning(f"Could not fetch profile for {user_id}: {e}")
            return {}

    def _normalize_url(self, url: str) -> str:
        """Normalize URLs for deduplication."""
        try:
            parsed = urlparse(url)
            scheme = parsed.scheme or "https"
            netloc = parsed.netloc.lower()
            if netloc.startswith("www."):
                netloc = netloc[4:]
            path = parsed.path.rstrip("/")
            tracking_params = {
                "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
                "gclid", "fbclid", "mc_cid", "mc_eid",
            }
            query_params = [
                (key, value)
                for key, value in parse_qsl(parsed.query, keep_blank_values=False)
                if key.lower() not in tracking_params
            ]
            query = urlencode(query_params, doseq=True)
            return urlunparse((scheme, netloc, path, "", query, ""))
        except Exception:
            return url

    def upsert_opportunity(self, card: OpportunityCard, embedding: Optional[List[float]] = None) -> str:
        """
        Insert or update an opportunity from an OpportunityCard.
        """
        if not self.client: return ""
        try:
            now = datetime.utcnow()
            recheck_at = now + timedelta(days=card.recheck_days)
            
            canonical_url = self._normalize_url(card.url)
            clean_title = " ".join((card.title or "").split())
            clean_org = " ".join((card.organization or "Unknown").split())

            # Prepare data payload
            opportunity_data = {
                "url": canonical_url,
                "title": card.title,
                "company": card.organization or 'Unknown',
                "location": card.location or 'Remote',
                "type": card.opportunity_type.value,
                "category": card.category.value,
                "suggested_category": card.suggested_category,
                "deadline": card.deadline.isoformat() if card.deadline else None,
                "start_date": card.start_date.isoformat() if card.start_date else None,
                "end_date": card.end_date.isoformat() if card.end_date else None,
                "posted_date": now.isoformat(),
                "skills": card.tags or [],
                "grade_levels": card.grade_levels or [],
                "description": card.summary or '',
                "requirements": card.requirements,
                "source_url": card.source_url or card.url,
                "extraction_confidence": card.extraction_confidence,
                "is_active": True,
                "remote": card.location_type.value == 'Online',
                "location_type": card.location_type.value,
                "applicants": 0,
                "recheck_at": recheck_at.isoformat(),
                "last_verified": now.isoformat(),
                "timing_type": card.timing_type.value,
                "is_expired": card.is_expired,
                "next_cycle_expected": card.next_cycle_expected.isoformat() if card.next_cycle_expected else None,
                "contact_email": card.contact_email,
                "application_url": card.application_url,
                "cost": card.cost,
                "time_commitment": card.time_commitment,
                "prizes": card.prizes,
            }
            
            if embedding is not None:
                opportunity_data["embedding"] = embedding

            # Check if URL already exists
            existing = self.client.table("opportunities").select("id").eq("url", canonical_url).limit(1).execute()
            
            existing_data = existing.data if existing.data else []
            
            if isinstance(existing_data, list) and len(existing_data) > 0:
                opp_id = existing_data[0]["id"]
                update_data = {**opportunity_data, "updated_at": now.isoformat()}
                self.client.table("opportunities").update(update_data).eq("id", opp_id).execute()
                return opp_id
            else:
                # Secondary dedupe: Title + Org
                if clean_title and clean_org:
                    alt_existing = (
                        self.client.table("opportunities")
                        .select("id")
                        .ilike("title", clean_title)
                        .ilike("company", clean_org)
                        .limit(1)
                        .execute()
                    )
                    alt_data = alt_existing.data if alt_existing.data else []
                    
                    if isinstance(alt_data, list) and len(alt_data) > 0:
                        opp_id = alt_data[0]["id"]
                        update_data = {**opportunity_data, "updated_at": now.isoformat()}
                        self.client.table("opportunities").update(update_data).eq("id", opp_id).execute()
                        return opp_id
                
                insert_data = {**opportunity_data, "created_at": now.isoformat(), "updated_at": now.isoformat()}
                res = self.client.table("opportunities").insert(insert_data).execute()
                res_data = res.data if res.data else []
                if isinstance(res_data, list) and len(res_data) > 0:
                    return res_data[0]["id"]
                return ""

        except Exception as e:
            logger.error(f"Error upserting opportunity {card.title}: {e}")
            raise

    def upsert_extracurricular(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Legacy upsert for extracurriculars table.
        Kept for backward compatibility.
        """
        if not self.client: return {}
        try:
            response = self.client.table("extracurriculars").upsert(
                data, on_conflict="url"
            ).execute()
            
            if response.data and isinstance(response.data, list):
                return response.data[0]
            return {}
        except Exception as e:
            logger.error(f"Error upserting extracurricular: {e}")
            raise

    def upsert_batch(self, items: List[Dict[str, Any]], table: str = "extracurriculars") -> List[Dict[str, Any]]:
        """
        Batch upsert items.
        """
        if not items or not self.client:
            return []
            
        results = []
        batch_size = 1000
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i+batch_size]
            try:
                response = self.client.table(table).upsert(
                    batch, on_conflict="url" if table in ["extracurriculars", "opportunities"] else "id"
                ).execute()
                
                if response.data and isinstance(response.data, list):
                    results.extend(response.data)
            except Exception as e:
                logger.error(f"Error batch upserting to {table}: {e}")
                raise
                
        return results

    def delete_expired_events(self) -> int:
        """
        Archive opportunities past their deadline.
        This updates 'opportunities' table (new logic) AND 'extracurriculars' (old logic).
        """
        if not self.client: return 0
        now = datetime.utcnow().isoformat()
        count = 0
        try:
            # New logic: Archive one-time opportunities
            res = self.client.table("opportunities").update({
                "is_active": False,
                "updated_at": now
            }).eq("is_active", True).lt("deadline", now).in_("timing_type", ["one-time", None]).execute()
            count += len(res.data) if res.data and isinstance(res.data, list) else 0
            
            # Old logic
            self.client.table("extracurriculars").delete().lt("end_date", now).execute()
            
            return count
        except Exception as e:
            logger.error(f"Error deleting expired events: {e}")
            return 0

    def search_extracurriculars(self, query_embedding: List[float], threshold: float = 0.78, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Semantic search for extracurriculars (Legacy).
        """
        if not self.client: return []
        try:
            response = self.client.rpc(
                "match_extracurriculars",
                {
                    "query_embedding": query_embedding,
                    "match_threshold": threshold,
                    "match_count": limit
                }
            ).execute()
            
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Error searching extracurriculars: {e}")
            return []

    def search_opportunities(self, query_embedding: List[float], threshold: float = 0.78, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Semantic search for opportunities (New).
        """
        if not self.client: return []
        try:
            response = self.client.rpc(
                "match_opportunities",
                {
                    "query_embedding": query_embedding,
                    "match_threshold": threshold,
                    "match_count": limit
                }
            ).execute()
            
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Error searching opportunities: {e}")
            return []

    def search_mentors(self, query_embedding: List[float], threshold: float = 0.78, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Semantic search for mentors.
        """
        if not self.client: return []
        try:
            response = self.client.rpc(
                "match_mentors",
                {
                    "query_embedding": query_embedding,
                    "match_threshold": threshold,
                    "match_count": limit
                }
            ).execute()
            
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Error searching mentors: {e}")
            return []

    def get_opportunity_by_id(self, opportunity_id: str) -> Optional[Dict[str, Any]]:
        if not self.client: return None
        try:
            response = self.client.table("opportunities").select("*").eq("id", opportunity_id).single().execute()
            return response.data if response.data else None
        except Exception as e:
            logger.error(f"Error fetching opportunity {opportunity_id}: {e}")
            return None

    def get_similar_opportunities(self, opportunity_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        if not self.client: return []
        try:
            response = self.client.rpc(
                "get_similar_opportunities",
                {
                    "opportunity_id": opportunity_id,
                    "match_count": limit
                }
            ).execute()
            
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Error finding similar opportunities: {e}")
            return []
