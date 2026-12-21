# LabScout Berkeley

Helps Berkeley undergrads find research labs that match their interests, understand what each lab works on, and write a specific cold email.

Student project, not affiliated with UC Berkeley.

## Scope

### Problem
Lab info is scattered across faculty pages, URAP, lab sites and word of mouth. Students cold-email PIs blind, or don't apply because they can't tell which labs fit.

### v1 (this repo)
| Feature | What it does |
|---|---|
| Search + filters | Full-text search over PI, group, summary, keywords and paper titles; filter by area and research center |
| Interest matching | Paste interests or a résumé blurb → ranked labs with "matched on …" terms (embedding similarity) |
| Paper summaries | Curated landmark papers + each PI's recent papers from OpenAlex, summarized in plain language |
| How to join | Per-lab joining status (undergrad path posted / grad admissions only / nothing posted), steps, forms, requirements and things to avoid, from each lab's own page. Filter with `GET /labs?join=undergrad` |
| PhD students | Current students from lab rosters, linked to their own sites |
| Cold-email starter | Template that cites a real paper, editable and copyable (never auto-sent) |

Seed data: 43 EECS faculty labs (data/labs.json), names, titles and areas taken from Berkeley EECS faculty pages, Dec 2026.

### Out of scope for v1
- Student reviews (response rate, mentorship). Needs CalNet login + moderation first.
- "Taking undergrads now" flag. Needs a reliable source, such as URAP or lab self-reporting.
- Mass email or any auto-send. It would annoy faculty and get the tool blocked.

### v2 ideas
1. Scrape URAP each semester and attach open listings to labs.
2. Lab self-service: PIs or grad students claim a lab and mark openings.
3. Berkeley login + moderated reviews.
4. Résumé PDF upload for matching.
5. Expand beyond EECS (Stats, BioE, CDSS).

### Success metrics
- Weekly active students during URAP and DARE application windows
- % of lab pages with recent papers fetched in the last 30 days
- Matches → lab-page clicks → email copies (funnel)

## Architecture

```
Next.js (web)  ──►  FastAPI (api)  ──►  Postgres + pgvector
                         ▲
        cron: python -m app.ingest refresh  ──►  OpenAlex API (recent papers)
                                            └─►  Claude API (optional summaries)
```

- **Matching:** each lab is embedded from summary + keywords + areas + paper titles. Queries are synonym-expanded (interp → interpretability, rl → reinforcement learning), embedded, and ranked by cosine similarity (pgvector `<=>` on Postgres, numpy-free dot product on SQLite).
- **Embedders:** `EMBEDDER=hashing` (default, no model download) or `EMBEDDER=minilm` (sentence-transformers, much better semantics, e.g. it won't confuse "LLM serving" with NLP labs). Use minilm in production.
- **Summaries:** with `ANTHROPIC_API_KEY` set, abstracts are summarized by `SUMMARY_MODEL`. Otherwise the first sentences of the abstract are used.

## Run it

```bash
# Everything (Postgres, API, web):
docker compose up --build
# web: http://localhost:3000   api docs: http://localhost:8000/docs

# Pull recent papers (run weekly):
docker compose exec api python -m app.ingest refresh
```

Local dev without Docker (SQLite):

```bash
cd backend && pip install -r requirements.txt
python -m app.ingest seed && uvicorn app.main:app --reload
cd ../frontend && npm install && npm run dev
```

Schema changed since your last run? There are no migrations yet, so reset the database with `docker compose down -v` (Alembic is a good v2 add).

Tests: `cd backend && pytest` (uses SQLite and a mocked OpenAlex).

## API

| Method | Path | Notes |
|---|---|---|
| GET | /labs?q=&area=&center= | search + filters |
| GET | /labs/{id} | detail, papers (recent first), email starter |
| POST | /match | `{"interests": "...", "k": 10}` |
| GET | /meta | areas, centers, count |

## Keeping joining info fresh
Joining policies change every semester. Re-check each lab's `join.source` page at the start of each semester and update `data/labs.json` (`status`, `steps`, `links`, `avoid`, `signals`, `checked`). One lab (Listgarten) is still `unchecked`: her site blocks automated access, so check it by hand.

## Adding a lab
Add an entry to `data/labs.json` (id, pi, dept, group, areas, centers, summary, keywords, optional papers), then run `python -m app.ingest seed`. Check facts against the lab's own page.

## Neon setup (optional CLI)
From the repo root on your own computer:

```bash
npm i -g neon@latest
neon login
neon init -y --agent claude-code --org-id <org-id> --project-id <project-id>
```

`neon init` writes the connection string to `.env` (gitignored). The app accepts `postgresql://` URLs as-is.

## Deploying
- DB: Neon or Supabase (both support pgvector)
- API: Fly.io or Render (backend/Dockerfile, set `DATABASE_URL`)
- Web: Vercel (set `NEXT_PUBLIC_API_URL`), and add the Vercel domain to `CORS_ORIGINS`
- Refresh: the GitHub Action in `.github/workflows/refresh.yml` runs weekly (add `DATABASE_URL` as a repo secret)
- At ~1k+ labs, add an HNSW index: `CREATE INDEX ON labs USING hnsw (embedding vector_cosine_ops);`
