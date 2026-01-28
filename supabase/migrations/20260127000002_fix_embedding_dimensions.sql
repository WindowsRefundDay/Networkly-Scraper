-- Migration: Add embedding columns and create RPC functions for semantic search
-- Using HALFVEC(768) to match gemini-embedding-001 output

-- Step 1: Add embedding column to opportunities table
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS embedding HALFVEC(768);

-- Add missing columns that may not exist
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS is_expired BOOLEAN DEFAULT FALSE;
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS timing_type TEXT CHECK (timing_type IN ('one-time', 'annual', 'recurring', 'rolling', 'ongoing', 'seasonal'));
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_verified TIMESTAMPTZ;
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS recheck_at TIMESTAMPTZ;
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS next_cycle_expected TIMESTAMPTZ;
ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS date_discovered TIMESTAMPTZ DEFAULT NOW();

-- Step 2: Create HNSW index for opportunities
CREATE INDEX IF NOT EXISTS opportunities_embedding_idx 
  ON opportunities USING hnsw (embedding halfvec_cosine_ops);

-- Step 3: Ensure extracurriculars has correct embedding dimension
-- First check if column exists, if so alter it, otherwise add it
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'extracurriculars' AND column_name = 'embedding') THEN
        ALTER TABLE extracurriculars ALTER COLUMN embedding TYPE HALFVEC(768);
    ELSE
        ALTER TABLE extracurriculars ADD COLUMN embedding HALFVEC(768);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS extracurriculars_embedding_idx 
  ON extracurriculars USING hnsw (embedding halfvec_cosine_ops);

-- Step 4: Create mentors table if not exists
CREATE TABLE IF NOT EXISTS mentors (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  institution TEXT,
  expertise TEXT[],
  profile_url TEXT,
  email TEXT,
  source TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  embedding HALFVEC(768)
);

CREATE INDEX IF NOT EXISTS mentors_embedding_idx 
  ON mentors USING hnsw (embedding halfvec_cosine_ops);

-- Step 5: Ensure projects has embedding column
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'projects' AND column_name = 'embedding') THEN
        ALTER TABLE projects ADD COLUMN embedding HALFVEC(768);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS projects_embedding_idx 
  ON projects USING hnsw (embedding halfvec_cosine_ops);

-- Step 6: Create or replace RPC functions

-- Match Opportunities
CREATE OR REPLACE FUNCTION match_opportunities (
  query_embedding HALFVEC(768),
  match_threshold FLOAT,
  match_count INT
)
RETURNS TABLE (
  id UUID,
  title TEXT,
  description TEXT,
  url TEXT,
  similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    o.id,
    o.title,
    o.description,
    o.url,
    1 - (o.embedding <=> query_embedding) AS similarity
  FROM opportunities o
  WHERE o.embedding IS NOT NULL
    AND 1 - (o.embedding <=> query_embedding) > match_threshold
  ORDER BY o.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Match Extracurriculars
CREATE OR REPLACE FUNCTION match_extracurriculars (
  query_embedding HALFVEC(768),
  match_threshold FLOAT,
  match_count INT
)
RETURNS TABLE (
  id INT,
  title TEXT,
  url TEXT,
  description TEXT,
  similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    e.id,
    e.title,
    e.url,
    e.description,
    1 - (e.embedding <=> query_embedding) AS similarity
  FROM extracurriculars e
  WHERE e.embedding IS NOT NULL
    AND 1 - (e.embedding <=> query_embedding) > match_threshold
  ORDER BY e.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Match Mentors
CREATE OR REPLACE FUNCTION match_mentors (
  query_embedding HALFVEC(768),
  match_threshold FLOAT,
  match_count INT
)
RETURNS TABLE (
  id INT,
  name TEXT,
  institution TEXT,
  expertise TEXT[],
  similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    m.id,
    m.name,
    m.institution,
    m.expertise,
    1 - (m.embedding <=> query_embedding) AS similarity
  FROM mentors m
  WHERE m.embedding IS NOT NULL
    AND 1 - (m.embedding <=> query_embedding) > match_threshold
  ORDER BY m.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Get Similar Opportunities
CREATE OR REPLACE FUNCTION get_similar_opportunities (
  opportunity_id UUID,
  match_count INT DEFAULT 5
)
RETURNS TABLE (
  id UUID,
  title TEXT,
  description TEXT,
  url TEXT,
  similarity FLOAT
)
LANGUAGE plpgsql
AS $$
DECLARE
  source_embedding HALFVEC(768);
BEGIN
  SELECT o.embedding INTO source_embedding
  FROM opportunities o
  WHERE o.id = opportunity_id;
  
  IF source_embedding IS NOT NULL THEN
    RETURN QUERY
    SELECT
      o.id,
      o.title,
      o.description,
      o.url,
      1 - (o.embedding <=> source_embedding) AS similarity
    FROM opportunities o
    WHERE o.id != opportunity_id
      AND o.embedding IS NOT NULL
      AND o.is_active = TRUE
    ORDER BY o.embedding <=> source_embedding
    LIMIT match_count;
  END IF;
END;
$$;
