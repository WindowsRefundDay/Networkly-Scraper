from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any
import logging

from app.services.embeddings import EmbeddingService
from app.services.supabase import SupabaseService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/search")
async def semantic_search(
    query: str,
    limit: int = Query(default=10, ge=1, le=50),
    threshold: float = Query(default=0.78, ge=0.0, le=1.0)
):
    embedding_service = EmbeddingService()
    supabase = SupabaseService()
    
    query_embedding = await embedding_service.embed_text(query)
    if not query_embedding:
        raise HTTPException(status_code=500, detail="Failed to generate embedding")
    
    results = supabase.search_opportunities(query_embedding, threshold=threshold, limit=limit)
    
    return {"results": results, "count": len(results)}


@router.get("/opportunities/{opportunity_id}/similar")
async def find_similar_opportunities(
    opportunity_id: str,
    limit: int = Query(default=5, ge=1, le=20)
):
    supabase = SupabaseService()
    
    similar = supabase.get_similar_opportunities(opportunity_id, limit=limit)
    
    return {"similar": similar, "count": len(similar)}


@router.get("/mentors/search")
async def search_mentors(
    query: str,
    limit: int = Query(default=10, ge=1, le=50),
    threshold: float = Query(default=0.78, ge=0.0, le=1.0)
):
    embedding_service = EmbeddingService()
    supabase = SupabaseService()
    
    query_embedding = await embedding_service.embed_text(query)
    if not query_embedding:
        raise HTTPException(status_code=500, detail="Failed to generate embedding")
    
    results = supabase.search_mentors(query_embedding, threshold=threshold, limit=limit)
    
    return {"results": results, "count": len(results)}
