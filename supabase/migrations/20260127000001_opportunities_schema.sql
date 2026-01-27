-- Create opportunities table if it doesn't exist
CREATE TABLE IF NOT EXISTS opportunities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  company TEXT NOT NULL,
  location TEXT NOT NULL,
  type TEXT NOT NULL,
  category TEXT NOT NULL,
  suggested_category TEXT,
  skills TEXT[] DEFAULT '{}',
  grade_levels INTEGER[] DEFAULT '{}',
  location_type TEXT CHECK (location_type IN ('In-Person', 'Online', 'Hybrid')),
  deadline TIMESTAMPTZ,
  posted_date TIMESTAMPTZ DEFAULT NOW(),
  start_date TIMESTAMPTZ,
  end_date TIMESTAMPTZ,
  cost TEXT,
  time_commitment TEXT,
  prizes TEXT,
  contact_email TEXT,
  application_url TEXT,
  logo TEXT,
  salary TEXT,
  duration TEXT,
  remote BOOLEAN DEFAULT FALSE,
  applicants INTEGER DEFAULT 0,
  requirements TEXT,
  source_url TEXT,
  url TEXT,
  extraction_confidence FLOAT DEFAULT 0.0,
  is_active BOOLEAN DEFAULT TRUE,
  is_expired BOOLEAN DEFAULT FALSE,
  timing_type TEXT CHECK (timing_type IN ('one-time', 'annual', 'recurring', 'rolling', 'ongoing', 'seasonal')),
  last_verified TIMESTAMPTZ,
  recheck_at TIMESTAMPTZ,
  next_cycle_expected TIMESTAMPTZ,
  date_discovered TIMESTAMPTZ DEFAULT NOW(),
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Add embedding column (using HALFVEC as per existing convention)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'opportunities' AND column_name = 'embedding') THEN
        ALTER TABLE opportunities ADD COLUMN embedding HALFVEC(1536);
    END IF;
END $$;

-- Create index for embedding
CREATE INDEX IF NOT EXISTS opportunities_embedding_idx ON opportunities USING hnsw (embedding halfvec_cosine_ops);

-- Create RPC function for matching opportunities
CREATE OR REPLACE FUNCTION match_opportunities (
  query_embedding HALFVEC(1536),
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
  WHERE 1 - (o.embedding <=> query_embedding) > match_threshold
  ORDER BY o.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
