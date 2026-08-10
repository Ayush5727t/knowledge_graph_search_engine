# Backend Walkthrough — Knowledge Graph Search Engine

This explains what's in `backend/`, why it's structured this way, and how
to extend it. Written so you can explain it to teammates/reviewers and
make changes yourself with confidence.

---

## 1. The big picture

Two databases, each doing what it's good at:

- **Neo4j** — the actual knowledge graph. Concepts, documents, entities,
  and the relationships between them (`MENTIONS`, `RELATED_TO`, etc).
  This is what gets *searched* and *traversed*.
- **PostgreSQL** — everything about *users*. Accounts, login credentials,
  search history, per-topic knowledge scores, bookmarks. This is
  relational data with no reason to live in a graph.

One FastAPI app sits in front of both, talking to Neo4j for graph
operations and Postgres for user operations. A request for "search for
X" never touches Postgres unless you're logged in (then it also logs to
your history). A request for "my profile" never touches Neo4j.

```
Client → FastAPI routes → Services → Neo4j driver / SQLAlchemy → DB
```

Routes never contain business logic or raw queries — they just validate
input, call a service method, and return the result. All the actual
Cypher and SQL lives in `app/services/`.

---

## 2. Folder-by-folder

```
backend/
├── app/
│   ├── main.py                  # app assembly — see §3
│   ├── core/
│   │   ├── config.py             # all settings, read from .env
│   │   ├── security.py           # password hashing + JWT
│   │   ├── rate_limit.py         # shared rate limiter
│   │   └── error_handlers.py     # turns DB errors into clean JSON responses
│   ├── db/
│   │   ├── neo4j_driver.py       # Neo4j connection lifecycle
│   │   ├── postgres.py           # Postgres connection lifecycle
│   │   └── bootstrap.py          # creates Neo4j constraints/index on startup
│   ├── models/
│   │   ├── schemas.py            # Pydantic — graph nodes/edges/search (API shapes)
│   │   ├── orm.py                # SQLAlchemy — User, SearchHistory, KnowledgeScore, Bookmark (DB tables)
│   │   └── user_schemas.py       # Pydantic — user/auth/history/knowledge/bookmark (API shapes)
│   ├── services/                 # all the actual logic lives here
│   │   ├── graph_service.py      # Neo4j: create/read/delete nodes & edges, traversal
│   │   ├── search_service.py     # Neo4j: full-text search
│   │   ├── ingestion_service.py  # Neo4j: bulk-load nodes/edges from your pipeline
│   │   └── user_service.py       # Postgres: users, auth, history, scores, bookmarks
│   └── api/
│       ├── deps.py               # dependency injection + auth guard (require_self)
│       └── routes/                # thin HTTP layer — one file per resource
│           ├── health.py
│           ├── search.py
│           ├── graph.py
│           ├── auth.py
│           └── users.py
├── migrations/                   # Alembic — versioned Postgres schema changes
├── scripts/example_ingest.py     # example of calling ingestion_service directly
├── tests/                        # 20 automated tests
├── requirements.txt
├── docker-compose.yml            # Neo4j + Postgres + backend, one command
├── Dockerfile
└── .env.example                  # copy to .env, fill in real secrets
```

**Rule of thumb for where new code goes:** if it talks to a database,
it's a service. If it handles an HTTP request/response, it's a route. If
it's a data shape, it's a schema (Pydantic) or a table (ORM).

---

## 3. `app/main.py` — how it all boots

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_neo4j()
    await run_bootstrap()      # ensures Neo4j constraints/index exist
    await connect_to_postgres()
    yield
    await close_neo4j_connection()
    await close_postgres_connection()
```

This runs once when the app starts and once when it shuts down. Both DB
connections are opened here and stored as module-level singletons
(`get_driver()` / `get_session()`), so every request reuses the same
connection pool instead of opening a new one each time.

Routers are registered with a shared `/api/v1` prefix. Global exception
handlers and the rate limiter middleware are attached here too.

---

## 4. Neo4j side (the graph)

### `graph_service.py` — CRUD + traversal

- `create_node(label, properties)` — `MERGE`s a node by `id` (so calling
  it twice with the same id updates rather than duplicates)
- `create_edge(source_id, target_id, relationship_type, properties)` —
  connects two existing nodes
- `get_neighbors(node_id, depth)` — variable-length traversal, capped at
  depth 3 so a bad request can't trigger a runaway query across your
  whole graph

Relationship types and labels are user input in some cases (e.g. from
your ingestion pipeline), and Cypher doesn't support parameterizing
labels/relationship types the way it does values — so
`_sanitize_identifier()` strips anything that isn't alphanumeric/
underscore before it's interpolated into a query string. This is the one
place raw string interpolation happens in Cypher, and it's deliberately
narrow.

### `search_service.py` — full-text search

Uses Neo4j's built-in full-text index (created once on startup by
`bootstrap.py`) rather than `CONTAINS`/regex matching, which doesn't
scale. `graph_expanded_search()` is a bonus mode: run the search, then
also pull in nodes directly connected to the top hits — useful for "show
me this AND what it's related to."

### `ingestion_service.py` — bulk loading

Built for your existing Python pipeline to call directly with in-memory
data — no file format required:

```python
await ingestion.ingest_nodes([{"id": "doc-1", "label": "Document", "properties": {...}}])
await ingestion.ingest_edges([{"source_id": "doc-1", "target_id": "ent-1", "relationship_type": "MENTIONS", "properties": {}}])
```

Batches records (1000 at a time) and writes with `UNWIND` + `MERGE`
instead of one query per record — this is the difference between
ingesting 100k nodes in seconds vs. minutes.

---

## 5. Postgres side (users)

### `orm.py` — the tables

| Table | Purpose |
|---|---|
| `users` | id, name, email, hashed_password |
| `search_history` | user_id, search_query, timestamp |
| `knowledge_scores` | one row per (user, topic) — `topic_id` matches a Neo4j node's `id`. Score 0-100 + a status (`not_started`/`in_progress`/`completed`) |
| `bookmarks` | user_id, topic_id |

`knowledge_scores` is the bridge between the two databases — it doesn't
duplicate the graph, it just references it by id.

### `user_service.py` — the logic

Handles registration (hashes the password before storing — **never**
plaintext), login (verifies the hash), and CRUD for history/scores/
bookmarks. `_derive_status()` is a placeholder scoring rule (score ≥ 80 →
completed) — swap this for your real knowledge-modeling logic whenever
that's designed.

---

## 6. Authentication — how a request gets authorized

1. `POST /auth/register` — hashes the password (bcrypt), stores the user
2. `POST /auth/login` — verifies the password, returns a JWT
   (`create_access_token`), valid 24h by default
3. Every subsequent request that needs to know "who is this" sends
   `Authorization: Bearer <token>`
4. `get_current_user` (in `deps.py`) decodes the token and loads the
   `User` row from Postgres
5. `require_self` wraps that and additionally checks the token's user
   actually matches the `{user_id}` in the URL — so you can't read
   someone else's history/scores/bookmarks even with a valid token, if
   it's not *your* token

`/search` uses a *softer* version of this: it works with or without a
token, but if a valid token is present, the query gets logged to that
user's history automatically.

---

## 7. Safety nets that aren't obvious from reading the routes

- **Rate limiting** (`core/rate_limit.py`) — login capped at 5/min,
  register at 10/min per IP, to blunt brute-force/bot signups
- **Error handling** (`core/error_handlers.py`) — if Neo4j or Postgres
  goes down or a query is malformed, the API returns a clean
  `{"detail": "..."}` with an appropriate status code instead of a raw
  Python stack trace
- **Readiness check** (`GET /health/ready`) — actually pings both
  databases and reports per-service status, unlike `/health` which just
  confirms the process is alive

---

## 8. How to make common changes

**Add a new node type to the graph** (e.g. a `"Course"` label):
1. Add `"Course"` to `INDEXED_LABELS` in `app/db/bootstrap.py` so it gets
   a uniqueness constraint and is covered by full-text search
2. That's it — `graph_service.create_node(label="Course", properties={...})`
   already works for any label

**Add a new API endpoint:**
1. Add the logic to the relevant service (or a new one if it's a new
   concern)
2. Add a route function in the matching file under `app/api/routes/`
3. If it needs auth, add `current_user: User = Depends(require_self)` (or
   just `Depends(get_current_user)` if it doesn't need to match a
   specific `{user_id}`)

**Change a Postgres table** (e.g. add a column to `User`):
1. Edit the model in `app/models/orm.py`
2. Run `alembic revision --autogenerate -m "describe the change"`
3. **Open the generated file in `migrations/versions/` and read it** —
   autogenerate is good but not perfect (it won't always detect a column
   rename correctly, for example)
4. Run `alembic upgrade head` to apply it

**Add a new graph algorithm** (BFS/DFS/Topological Sort/Shortest Path —
still open from your Phase 4 plan):
- Add a method to `graph_service.py` that runs the appropriate Cypher
  (Neo4j has built-in path-finding: `shortestPath()`, or use the Graph
  Data Science library for more advanced algorithms), then expose it as
  a new route in `graph.py`

---

## 9. Running it / testing it

```bash
docker compose up --build      # everything, one command
pytest -v                      # 20 tests, runs without Docker (uses SQLite)
```

Tests split into two kinds:
- **Real integration tests** (`test_auth.py`, `test_users.py`) — hit an
  actual (SQLite-backed) database, so they catch real logic bugs
- **Stubbed tests** (`test_graph_and_search.py`) — Neo4j isn't available
  in a typical CI/test environment, so these swap in fake in-memory
  services via `app.dependency_overrides` to test the route layer
  (validation, status codes) without needing a live graph DB

---

## 10. What's *not* built yet (be upfront about this if presenting)

- **Graph algorithms** (BFS/DFS/Topological Sort/Shortest Path) — Phase 4
  in your plan, not started
- **Query preprocessing / NL→Cypher / semantic understanding** — this is
  explicitly your NLP pipeline's job per your architecture doc, not this
  backend's; the backend just exposes the graph once your pipeline has
  populated it
- **CI (GitHub Actions)** — tests exist and pass locally, but nothing
  runs them automatically on push yet
- **Refresh tokens** — access tokens just expire after 24h with no
  renewal flow
