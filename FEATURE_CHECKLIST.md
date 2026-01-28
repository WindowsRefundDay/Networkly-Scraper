# Networkly Features Checklist & Audit

This document tracks the implementation status of key features within the `Networkly-scrape` service as of January 2026.

## 🔍 Discovery & Search
- [x] **Natural-language search**: Gemini 2.5 generates specific search queries from user intent.
- [x] **Semantic search**: Uses `pgvector` in Supabase for meaning-based matching (0.78-0.80 threshold).
- [x] **Profile-aware results**: `discover/stream` fetches user profile data (interests/goals) to tailor queries.
- [x] **Auto-discovery**: Service performs live web searches via SearXNG when DB results are insufficient.
- [x] **High Performance**: Parallelized scraping and extraction designed for <30s results.

## 🧠 Personalized Recommendations
- [x] **Profile-driven**: Suggestions tailored to interests, passions, and grade levels stored in Supabase.
- [x] **Goal-based**: Can handle specific project goals via query generation prompts.
- [ ] **Learning System**: Currently logic is static per request; long-term learning/weight adjustment is a planned enhancement.
- [x] **Hybrid Mix**: Combines local (location extraction), online, and national opportunities.

## 🏆 Extracurricular Opportunities
- [x] **Wide Range**: Supports Competitions, Clubs, Internships, Fellowships, Summer Programs, and Volunteering.
- [x] **Rich Data Extraction**:
    - [x] Plain English Description/Summary
    - [x] Host Organization
    - [x] Location (Online vs In-person)
    - [x] Deadlines & Start/End Dates
    - [x] Original Source Link
    - [x] Status (Open/Closed/Expired)

## 📅 Events & Things to Attend
- [x] **Type Detection**: In-person (workshops, seminars) and Online (webinars, hackathons).
- [x] **Freshness**: Automated cleaning of expired events via Cloud Scheduler jobs.
- [x] **Filtering**: Tag-based and semantic filtering by topic and time window.

## 🧪 Projects & Goal-Based Discovery
- [x] **Goal Alignment**: Users can input a "Project Goal" which Vertex AI uses to generate highly specific search patterns.
- [x] **Mentors & People**: Specialized `search_mentors` endpoint to find people who can help.

## 👨‍🏫 Research Mentor / Professor Finder
- [x] **Targeted Search**: Find professors by topic, institution, or research area.
- [x] **Outreach Ready**: Extracts contact info (where available) and links to original lab/profile pages.

## 🧭 Categories & Organization
- [x] **Clean Categorization**: Opportunities split into Events, Programs, Competitions, and Research.
- [x] **Semantic Grouping**: Similar opportunities are grouped using vector similarity (see `/similar` endpoint).

## ⏳ Freshness & Accuracy
- [x] **Expiration Logic**: Auto-archives opportunities past their deadline.
- [x] **Cycle Detection**: Detects annual/recurring cycles to predict next opportunity windows.

## 🧾 Transparency & Trust
- [x] **Direct Links**: No mystery listings; every result links to the original application or landing page.
- [x] **Verified Hosts**: Always shows who is hosting the opportunity.

---

### **Implementation Observations**
*   **Vertex AI (Gemini 2.5 Flash)**: Powering the core extraction engine with high reliability.
*   **Supabase Vector**: Efficient storage and retrieval of semantic embeddings.
*   **FastAPI Parallelism**: Heavy use of `asyncio.gather` for simultaneous web-search and scraping.
