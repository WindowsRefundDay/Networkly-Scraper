Architecture Overview
The system is a Dockerized FastAPI service deployed on Google Cloud (e.g. Cloud Run). It uses Vertex AI models (Gemini 2.5+) for AI tasks and a Supabase Postgres backend to store data. All data (events/opportunities/projects/mentors) is stored in Supabase tables with pgvector extensions for semantic search
. We design two pipelines:
On-Demand Search: Triggered by a user query when existing DB results are insufficient. A FastAPI endpoint takes the user’s profile (interests, location, project goals, etc.), embeds it, and searches the local DB via pgvector. If no relevant matches are found, it dynamically launches a live search: a Vertex AI Gemini model generates specialized web search queries based on the profile (using its reasoning and Google Search grounding capabilities)
. The system fetches results (via a Google Search API or similar), scrapes each source page for title/description/dates/host, and uses a Vertex AI function or LLM to extract and normalize fields (start/end dates, host, etc.). New opportunities are immediately inserted into Supabase and returned to the user. Because this runs on-demand, it must complete quickly (within ~30 s), so it uses parallel fetching, caching, and minimal (semantic) filtering. Embeddings generated (via Vertex embedding models) are stored for each new entry to enable fast semantic matching in future.
All-Rounded Daily Crawl: A scheduled job runs (via Cloud Scheduler or pg_cron in Supabase) once per day. It uses a broad list of query templates and known sources to discover all new high-school opportunities/events. For example, it might iterate over categories like “STEM competitions,” “summer programs,” “online seminars,” etc., and use Google search or public lists to find URLs. Each discovered event page is fetched, parsed for details (title, description, dates, host, URL, categories), and classified (e.g. seminar vs competition vs project). We use Vertex AI (Gemini 2.5+) for tasks like summarization or structured extraction if needed. Each new item is upserted into Supabase (avoiding duplicates by URL or title) with its semantic embedding. The job also checks for expired entries: if the current date is past an event’s end_date, that entry is flagged or removed. In this way, the database grows continuously with minimal manual effort, covering as many opportunities as possible.
Both pipelines share the same underlying semantic-search architecture: all entries are stored in Supabase with a text embedding (vector) column. We use the vector (pgvector) extension to index these embeddings
. This enables “smart” search: user queries and profiles are embedded (using a Vertex embedding model) and compared via cosine similarity against event embeddings. This hybrid semantic filtering ensures relevance beyond keyword matches
.
Supabase Schema and Embeddings
We store opportunities and projects in Postgres tables on Supabase. For example, an extracurriculars table might look like:
-- Enable extensions
create extension if not exists vector;  -- pgvector
-- Create table for extracurriculars/opportunities
create table extracurriculars (
  id           serial       primary key,
  title        text         not null,
  description  text,
  category     text,          -- e.g. 'competition','seminar','internship','online'
  tags         text[],       -- array of free-text tags/keywords
  url          text,         -- original URL
  host         text,         -- organizing institution or site
  start_date   date,
  end_date     date,
  created_at   timestamp with time zone default now(),
  updated_at   timestamp with time zone default now(),
  embedding    vector(1536)  -- semantic embedding of the title+description:contentReference[oaicite:6]{index=6}:contentReference[oaicite:7]{index=7}
);
Each row’s embedding column stores a semantic vector (we choose e.g. 1536 dimensions, from a Vertex AI embedding model)
. When a new entry is inserted or updated, a trigger can queue a job to compute its embedding. We can use Supabase’s pgvector extension for indexing and pg_cron/pgmq to automate embedding generation
. For example, enable pgvector, pgmq, pg_net and pg_cron extensions in SQL. Then set up a trigger (via an Edge Function or background worker) to call the Vertex AI embedding API whenever a row is inserted or its description changes. This keeps the vector store in sync
. We might also have supporting tables:
users (profiles, interests, location, etc.),
projects (user-defined research projects, goals, etc.),
mentors or professors (expert listings for the “find a professor” feature) with fields like expertise, institution, profile_url, also stored with embeddings.
These can all be queried with the same semantic search approach. In summary, pgvector makes our database a unified vector search store
, and Supabase triggers/Edge Functions can automate embedding updates
.
On-Demand Discovery System
When a student or agent queries the FastAPI endpoint with a profile or search, the system first performs a semantic DB search: it embeds the query/profile and finds similar extracurricular entries via pgvector (fast in-database cosine similarity search). If the results are unsatisfactory (e.g. below a relevance threshold or empty), the system falls back to live discovery:
Contextual Query Generation: A Vertex AI Gemini model (v2.5+) is prompted with the student’s profile (interests, location, school activities, project goals, etc.) and asked to generate web-search queries or topics. For example: “List keyphrases to find high-school STEM events in [City] related to [interest]”. Gemini 2.5’s strong reasoning and grounding with Google Search helps formulate effective queries
.
Web Search and Scraping: Using the queries, the system programmatically performs web searches (via a Google Search API or a scraping library like SerpAPI or googlesearch in Python). The first ~10 results per query are fetched. For each link, we retrieve the page HTML.
Information Extraction: From each page, we extract structured info. We may use a combination of HTML parsing (BeautifulSoup) and a Vertex LLM. For example, we pass page text or key snippets into Gemini with a prompt like “Extract the event title, description, start and end dates, and hosting organization from this webpage”. Gemini 2.5 can output structured JSON fields. This ensures even poorly formatted pages yield usable data.
Filtering & Deduplication: We discard irrelevant or duplicate results (checking by URL or title against existing DB). We verify dates (e.g. using a date-parser library) to ensure the event hasn’t passed. Valid new entries are then inserted into Supabase (via its API or client library), with all fields set and a call to compute its embedding (either immediately or via the trigger/queue).
Return to User: The new entries are also returned in the FastAPI response. Since this happens in real-time, we keep it lean: e.g. only top 5–10 results. The whole on-demand search aims for <30 s latency, parallelizing fetches and extraction. The use of embeddings also speeds up relevance ranking. In practice, Gemini’s model latency is acceptable for small prompts, and we ensure only the most promising sources are sent to the LLM.
By combining database search with Vertex-powered query generation and extraction, the on-demand system is fast and expansive: it finds many new activities relevant to the profile, even beyond the pre-indexed set, while maintaining relevance. Using embeddings for the initial search and filtering guarantees semantic matching (students see meaningful results)
.
All-Rounded Daily Crawl
Separately, a daily job (triggered by Cloud Scheduler or pg_cron) runs a broader discovery pipeline to continually expand the database. This “harvest” job operates in multiple phases:
Seed Query Generation: We maintain a configuration of broad topics/categories (e.g. “math competitions 2025”, “science summer program for high school”, “online coding workshops”) and high-school relevant sources (education sites, government pages, student-run forums). A Vertex Gemini model can assist by generating new search queries each day or by paraphrasing queries to cover long tail terms.
Bulk Search & Scrape: For each query, the system fetches results similarly to on-demand. It may also crawl known list-aggregation pages (e.g. sites that list scholarships or events). For each unique URL found, it downloads and parses content.
Content Processing: Using either code heuristics or Vertex AI for natural language tasks, we extract and normalize fields: title, description, dates, host, category, and tags. For example, Gemini might classify an event into a category (“robotics competition” vs “online seminar”) or clean up the description. The model can also help fetch the “original URL” if the query hit an aggregated listing (ensuring we credit the source page).
Database Upsert: Each item is upserted into Supabase. If an event with the same url or title already exists, we update it (refreshing info or extending date if changed). Otherwise, we insert a new row. A Postgres trigger enqueues an embedding generation job (using pgmq or Edge Functions) as before
.
Cleanup: For all entries with an end_date that is today or in the past, we run a check. If the date has passed, that entry is deleted or marked inactive. This ensures stale events are removed automatically. A cron task (in the same pipeline) scans for expired dates daily.
This daily crawl ensures we’re “covering all bases” by continually ingesting new listings. It scales by parallelizing across multiple query threads and by leveraging Vertex AI for quick semantic operations (e.g. we could use embeddings to dedupe similar events or to cluster by topic). In the future, the queries can be weighted by popularity or ease (e.g. focusing on high-demand categories), but initially it is exhaustive to maximize coverage.
Model Usage and Costs
All AI work uses Vertex AI’s managed models (Gemini 2.5+ for LLM tasks, and Vertex text-embedding models for vectors). We deliberately choose up-to-date models: Gemini 2.5 Pro is Google’s top-of-line model for complex reasoning
. We use it (via Vertex’s Gen AI API) for generating search queries, extracting structured data, and any summarization or classification. For embeddings, we use Vertex’s text embedding API (e.g. gemini-embedding-001 or PaLM2 embeddings) to compute vectors of descriptions and queries
. These vectors power our semantic search. To save cost, most daily processing can use the cheaper embedding endpoints or even smaller LLM configurations for simple tasks, reserving Gemini 2.5 only for the most complex reasoning. We also use caching: once an event is embedded, we never re-embed it unless updated. Since the container runs on Google Cloud, using Vertex AI is efficient (low latency and high throughput). For daily heavy loads, one can use Vertex’s batching or provisioned throughput for speed, but initial design uses standard on-demand API calls. Because we have Vercel credits only for hosting the app UI, the backend on GCP should aim for minimal overhead: e.g. use modest parallelism and rely on Supabase (hosted) for storage.
Deployment & Scalability
The entire application (FastAPI app + daily worker) runs inside a Docker container on Google Cloud (e.g. Cloud Run or a Compute instance). We can use a Python base image with FastAPI; for example, a Dockerfile might start from python:3.10, install fastapi, uvicorn, google-genai, requests, etc., copy the code, and set CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "80"]
. Environment variables store credentials for Supabase (URL, API key) and Google Cloud (service account for Vertex AI). For scheduling, one approach is to use Cloud Scheduler + Pub/Sub to trigger the container’s “daily crawl” endpoint once a day. Alternatively, we enable the pg_cron extension in Supabase to schedule an “SELECT run_daily_crawl();” job every 24h, if we implement the crawl logic as a Supabase function or via Edge Function call. In either case, the system is fully automated. All services are stateless aside from the DB, so horizontal scaling is easy. The on-demand endpoint can scale with user load; the daily job can be distributed across multiple worker instances if needed. Semantic indexing via pgvector is efficient at scale (Supabase can handle millions of vectors with an index).
Supabase Table Setup (Example)
To summarize, here’s an example SQL snippet to create the main table in Supabase (you can run via the SQL editor or CLI):
-- Enable pgvector for semantic search
create extension if not exists vector; 

-- Table for events/opportunities
create table extracurriculars (
  id          serial primary key,
  title       text not null,
  description text,
  category    text,
  tags        text[],
  url         text unique,
  host        text,
  start_date  date,
  end_date    date,
  created_at  timestamptz default now(),
  updated_at  timestamptz default now(),
  embedding   vector(1536)
);
This table has a vector(1536) column for embeddings
. You would also set up triggers (or Edge Functions) to fill embedding on insert/update
. Additional tables (users, projects, mentors) can be defined similarly, each with its own embedding column.
Key Points
Use FastAPI in Docker on GCP for the app logic
.
Store data in Supabase with pgvector; automate embedding updates via Supabase tools
.
Semantic search: embed queries/profiles and search vector DB (no outdated keyword search)
.
On-demand pipeline: fall back to Vertex-guided Google search when DB has no match. Rapidly fetch and parse results.
Daily crawl: run broad Google searches & scrapers each night, ingest everything new, and clean up expired entries.
Vertex AI models: use Gemini 2.5+ for all complex reasoning/extraction tasks
 and Vertex embedding API for vectors.
Configurable and open: the search queries and scraping targets are data-driven (configurable), and the system always seeks original URLs for sources.
Cost-sensitive: use free credits (Supabase tier, small Vertex models where possible) and efficient cloud jobs (Cloud Scheduler) to keep it cheap.
This design covers all categories of interest (in-person events, online events, research projects, mentor-finding, etc.) under one framework of discovering, indexing, and semantically searching opportunities based on user profiles. All components (API, crawler, ML calls, DB) are containerized or managed in the cloud, making the system robust and scalable. Sources: We use Vertex AI’s Generative AI and Embeddings APIs
, and follow Supabase’s recommendations for semantic search with pgvector and asynchronous embedding updates
. These ensure modern model quality and a scalable architecture.