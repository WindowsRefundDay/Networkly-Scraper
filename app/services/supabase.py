from supabase import create_client, Client
from app.config import settings
import logging
from typing import List, Dict, Any, Optional
from datetime import date

logger = logging.getLogger(__name__)

class SupabaseService:
    def __init__(self):
        self.url = settings.SUPABASE_URL
        self.key = settings.SUPABASE_KEY
        self.client: Client = create_client(self.url, self.key)

    def upsert_extracurricular(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Upsert a single extracurricular event.
        """
        try:
            response = self.client.table("extracurriculars").upsert(
                data, on_conflict="url"
            ).execute()
            
            if response.data:
                return response.data[0]
            return {}
        except Exception as e:
            logger.error(f"Error upserting extracurricular: {e}")
            raise

    def upsert_batch(self, items: List[Dict[str, Any]], table: str = "extracurriculars") -> List[Dict[str, Any]]:
        """
        Batch upsert items.
        """
        if not items:
            return []
            
        results = []
        batch_size = 1000
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i+batch_size]
            try:
                response = self.client.table(table).upsert(
                    batch, on_conflict="url" if table == "extracurriculars" else "id"
                ).execute()
                
                if response.data:
                    results.extend(response.data)
            except Exception as e:
                logger.error(f"Error batch upserting to {table}: {e}")
                raise
                
        return results

    def delete_expired_events(self) -> int:
        """
        Delete events where end_date < today.
        """
        today = date.today().isoformat()
        try:
            response = self.client.table("extracurriculars").delete().lt("end_date", today).execute()
            return len(response.data) if response.data else 0
        except Exception as e:
            logger.error(f"Error deleting expired events: {e}")
            return 0

    def search_extracurriculars(self, query_embedding: List[float], threshold: float = 0.78, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Semantic search for extracurriculars.
        """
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

    def search_mentors(self, query_embedding: List[float], threshold: float = 0.78, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Semantic search for mentors.
        """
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
