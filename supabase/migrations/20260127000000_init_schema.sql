-- Enable extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- 1. Extracurriculars Table
CREATE TABLE extracurriculars (
  id SERIAL PRIMARY KEY,
  title TEXT NOT NULL,
  description TEXT,
  category TEXT,
  tags TEXT[],
  url TEXT UNIQUE,
  host TEXT,
  start_date DATE,
  end_date DATE,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW(),
  embedding HALFVEC(1536)
);

CREATE INDEX ON extracurriculars USING hnsw (embedding halfvec_cosine_ops);

-- 2. Users Table
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE,
  name TEXT,
  interests TEXT[],
  location TEXT,
  grade_level TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Projects Table
CREATE TABLE projects (
  id SERIAL PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  title TEXT NOT NULL,
  description TEXT,
  goals TEXT[],
  created_at TIMESTAMPTZ DEFAULT NOW(),
  embedding HALFVEC(1536)
);

CREATE INDEX ON projects USING hnsw (embedding halfvec_cosine_ops);

-- 4. Mentors Table
CREATE TABLE mentors (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  institution TEXT,
  expertise TEXT[],
  profile_url TEXT,
  email TEXT,
  source TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  embedding HALFVEC(1536)
);

CREATE INDEX ON mentors USING hnsw (embedding halfvec_cosine_ops);

-- RPC Functions for Semantic Search

-- Match Extracurriculars
CREATE OR REPLACE FUNCTION match_extracurriculars (
  query_embedding HALFVEC(1536),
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
  WHERE 1 - (e.embedding <=> query_embedding) > match_threshold
  ORDER BY e.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Match Mentors
CREATE OR REPLACE FUNCTION match_mentors (
  query_embedding HALFVEC(1536),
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
  WHERE 1 - (m.embedding <=> query_embedding) > match_threshold
  ORDER BY m.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
