# Backend — Graph Search Engine

FastAPI + Neo4j backend for a graph-based search engine. Exposes REST
endpoints for full-text search over graph nodes, graph-expanded search
(seed hits + connected neighbors), and CRUD/traversal on the graph itself.

## Stack

- **FastAPI** — async REST API
- **Neo4j** — graph database + full-text search index (concepts, topics, relationships)
- **PostgreSQL** (SQLAlchemy 2.0 async) — users, search history, knowledge scores, bookmarks
- **Pydantic v2** — request/response validation

## Project layout

```
backend/
├── app/
│   ├── main.py              # FastAPI app + startup/shutdown lifespan
│   ├── core/
│   │   ├── config.py        # env-driven settings
│   │   └── security.py      # password hashing + JWT create/verify
│   ├── db/
│   │   ├── neo4j_driver.py  # neo4j driver singleton
│   │   ├── bootstrap.py     # constraints + fulltext index setup (idempotent)
│   │   └── postgres.py      # sqlalchemy async engine/session
│   ├── models/
│   │   ├── schemas.py       # Pydantic models — graph nodes/edges/search
│   │   ├── orm.py           # SQLAlchemy models — User, SearchHistory, KnowledgeScore, Bookmark
│   │   └── user_schemas.py  # Pydantic models — user/history/knowledge/bookmark/auth
│   ├── services/
│   │   ├── graph_service.py     # node/edge CRUD, neighbor traversal (Neo4j)
│   │   ├── search_service.py    # fulltext + graph-expanded search (Neo4j)
│   │   ├── ingestion_service.py # bulk node/edge loading from pipeline output (Neo4j)
│   │   └── user_service.py      # users, auth, history, knowledge scores, bookmarks (Postgres)
│   └── api/routes/          # health, search, graph, auth, users endpoints
├── tests/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Quickstart

### Option A: Docker Compose (backend + Neo4j together)

```bash
cd backend
cp .env.example .env
docker compose up --build
```

API docs at http://localhost:8000/docs
Neo4j browser at http://localhost:7474 (user: `neo4j`, pass: `changeme`)

### Option B: Local Python, Neo4j elsewhere

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # point NEO4J_URI/USER/PASSWORD at your instance
uvicorn app.main:app --reload
```

On startup, the app automatically ensures uniqueness constraints and a
full-text index (`app/db/bootstrap.py`) exist — safe to run repeatedly.

## API overview

| Method | Path                              | Description                          |
|--------|-----------------------------------|---------------------------------------|
| GET    | `/api/v1/health`                  | Liveness check                        |
| GET    | `/api/v1/search?q=...`            | Full-text search                      |
| GET    | `/api/v1/search?q=...&expand=true`| Search + connected neighbor nodes     |
| POST   | `/api/v1/graph/nodes`             | Create/upsert a node                  |
| GET    | `/api/v1/graph/nodes/{id}`        | Get a node by id                      |
| DELETE | `/api/v1/graph/nodes/{id}`        | Delete a node (and its relationships) |
| POST   | `/api/v1/graph/edges`             | Create/upsert an edge between nodes   |
| GET    | `/api/v1/graph/nodes/{id}/neighbors?depth=1` | Traverse neighbors          |
| GET    | `/api/v1/graph/algorithms/bfs/{id}`          | Breadth-first traversal (Phase 4) |
| GET    | `/api/v1/graph/algorithms/dfs/{id}`          | Depth-first traversal (Phase 4) |
| GET    | `/api/v1/graph/algorithms/shortest-path?source_id=..&target_id=..` | Shortest path between two nodes (Phase 4) |
| GET    | `/api/v1/graph/algorithms/directed/{id}`     | Outgoing relationships only (Phase 4) |
| GET    | `/api/v1/graph/algorithms/reverse/{id}`      | Incoming relationships only (Phase 4) |
| GET    | `/api/v1/graph/algorithms/relationship-filtered/{id}?relationship_type=..` | Follow only one relationship type (Phase 4) |
| GET    | `/api/v1/graph/algorithms/combined/{id}`     | Adaptive traversal — widens only if needed (Phase 4) |
| GET    | `/api/v1/graph/algorithms/topological-sort?relationship_type=..` | Dependency-ordered sort (Phase 4) |
| POST   | `/api/v1/auth/register`           | Create an account                     |
| POST   | `/api/v1/auth/login`              | Log in, get a JWT access token        |
| GET    | `/api/v1/users/{id}`              | Get user profile *(auth required)*    |
| POST   | `/api/v1/users/{id}/history`      | Log a search query *(auth required)*  |
| GET    | `/api/v1/users/{id}/history`      | Get recent search history *(auth required)* |
| POST   | `/api/v1/users/{id}/knowledge`    | Upsert a knowledge score for a topic *(auth required)* |
| GET    | `/api/v1/users/{id}/progress`     | Get all knowledge scores for a user *(auth required)* |
| POST   | `/api/v1/users/{id}/bookmarks`    | Bookmark a topic *(auth required)*    |
| GET    | `/api/v1/users/{id}/bookmarks`    | List bookmarked topics *(auth required)* |
| DELETE | `/api/v1/users/{id}/bookmarks/{topic_id}` | Remove a bookmark *(auth required)* |

All `/users/{id}/...` routes require a `Bearer` token whose subject
matches `{id}` — otherwise you get a 403, even if the token is valid for
a *different* user. There's no separate admin/role system yet; every user
can only read/write their own data.

### Example: register, log in, call a protected route

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Ayush", "email": "ayush@example.com", "password": "supersecret"}'

# login uses OAuth2 form encoding (username field carries the email)
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=ayush@example.com&password=supersecret"
# -> {"access_token": "...", "token_type": "bearer"}

curl http://localhost:8000/api/v1/users/<your-user-id> \
  -H "Authorization: Bearer <access_token>"
```

### Example: index a document node

```bash
curl -X POST http://localhost:8000/api/v1/graph/nodes \
  -H "Content-Type: application/json" \
  -d '{"label": "Document", "properties": {"title": "Intro to Graphs", "content": "..."}}'
```

### Example: search

```bash
curl "http://localhost:8000/api/v1/search?q=graphs&expand=true"
```

## Phase 4: Graph Algorithms

`app/services/graph_algorithms_service.py` — separate from
`graph_service.py` on purpose: that file is basic CRUD + generic
neighbor traversal, this one is the specific named algorithms from your
Phase 4 plan.

**Where this came from:** your team already researched and benchmarked
BFS, DFS, Shortest Path, and several other traversal strategies in
`GRAPH-DESIGN/phase3.ipynb` (see
`GRAPH-DESIGN/Knowledge Graph & Traversal Evaluation — Summary.md` for
the F1/timing results). That notebook code is standalone research —
synchronous driver, matches nodes by a `name` property. This service
adapts the same logic for the actual running API — async driver,
matches by `id` (consistent with the rest of this backend).

| Algorithm | Method | What it does |
|---|---|---|
| BFS | `bfs(start_id, max_depth, limit)` | Level-by-level traversal, one query per depth (not per node) |
| DFS | `dfs(start_id, max_depth, limit)` | Iterative stack (not recursive — avoids Python recursion limits) |
| Shortest Path | `shortest_path(source_id, target_id)` | Neo4j's built-in `shortestPath()` |
| Directed | `directed_traversal(start_id, limit)` | Outgoing relationships only |
| Reverse | `reverse_traversal(start_id, limit)` | Incoming relationships only |
| Relationship-Filtered | `relationship_filtered(start_id, relationship_type, limit)` | Follow only one relationship type |
| Combined/Adaptive | `combined_traversal(start_id, minimum_results, limit)` | Starts narrow, widens only if there aren't enough results yet |
| **Topological Sort** | `topological_sort(relationship_type, label)` | **New — wasn't in the notebook.** Kahn's algorithm, orders nodes so every edge `(a)-[REL]->(b)` has `a` before `b`. Useful for ordering topics by prerequisite relationships into a valid learning-path order. |

**Topological Sort will raise on a cycle** (`ValueError`, surfaced as a
409 from the API) — a real possibility in an auto-extracted knowledge
graph, not just a theoretical edge case, so don't be surprised if you
hit it once real data is loaded. If you do, it usually means the
`relationship_type` you sorted on isn't actually acyclic in your data —
worth checking your graph construction pipeline for that.

**Testing note:** Kahn's algorithm (topological sort's core logic) is
separated into a standalone pure function specifically so it can be
tested without a database connection — see
`tests/test_graph_algorithms.py` for real inputs (a DAG, a cycle, a
diamond shape, a linear chain) with actual assertions, not just "does it
run." BFS/DFS/etc. need a real graph to test meaningfully, so
`tests/test_algorithms_routes.py` tests the route layer (validation,
status codes) via stub services instead — same pattern used for
`graph.py`/`search.py`. If you get Neo4j available in CI, true
integration tests against real graph data would be the natural next
step to actually validate the Cypher itself, not just the routing
around it.

## Where your existing Python pipeline plugs in

### Bulk ingestion

`app/services/ingestion_service.py` — `IngestionService` — is built to be
called directly from your pipeline with in-memory Python objects, no file
format required:

```python
from app.services.ingestion_service import IngestionService
from app.db.neo4j_driver import get_driver

ingestion = IngestionService(get_driver())

nodes = [
    {"id": "doc-1", "label": "Document", "properties": {"title": "...", "content": "..."}},
]
edges = [
    {"source_id": "doc-1", "target_id": "ent-1", "relationship_type": "MENTIONS", "properties": {}},
]

node_result = await ingestion.ingest_nodes(nodes)   # ingest nodes first
edge_result = await ingestion.ingest_edges(edges)   # then edges between them
```

- Records are batched (default 1000/batch) and written with `UNWIND` +
  `MERGE`, so this stays fast even for large loads.
- Nodes with mixed labels can be passed in the same list — they're grouped
  by `label` internally.
- Both endpoint nodes of an edge must already exist, so always ingest
  nodes before the edges that reference them.
- Malformed records (missing `id`/`label` for nodes, or
  `source_id`/`target_id`/`relationship_type` for edges) are skipped and
  returned in `result.skipped` rather than failing the whole batch.
- If your pipeline is synchronous, use `run_ingestion_sync(nodes, edges)`
  from the same module as a blocking wrapper — just don't call it from
  inside the FastAPI app's own event loop.

See `scripts/example_ingest.py` for a runnable end-to-end example
(`python -m scripts.example_ingest`).

### Other integration points

- **Ranking/scoring**: extend `SearchService` to blend Neo4j's fulltext
  `score` with your own signals (PageRank via GDS, embeddings similarity,
  etc.) before returning results.
- **Schema**: update `INDEXED_LABELS` / `INDEXED_PROPERTIES` in
  `app/db/bootstrap.py` to match your actual node types.

## Postgres: users, history, knowledge scores, bookmarks

Per your architecture doc — Neo4j holds concepts/relationships, Postgres
holds everything about users. Tables live in `app/models/orm.py`:

- **`users`** — id, name, email, `hashed_password` (nullable — wire in
  once you add auth), created_at
- **`search_history`** — user_id, search_query, timestamp
- **`knowledge_scores`** — one row per (user, topic); `topic_id` matches
  the `id` of the corresponding node in Neo4j. `status` defaults from
  `score` via simple thresholding in `user_service._derive_status` (>=80
  → completed, >0 → in_progress) — replace with your real scoring logic
  as your knowledge-modeling design firms up.
- **`bookmarks`** — user_id, topic_id

### Migrations (Alembic)

Schema changes go through Alembic, not `create_all` — versioned and
reviewable, matches what you'd want for a graded/reviewed project.

```bash
# apply all pending migrations (run this before first startup, and
# after pulling any schema change)
alembic upgrade head

# after changing a model in app/models/orm.py, generate a new migration
alembic revision --autogenerate -m "describe the change"
# review the generated file in migrations/versions/ before applying —
# autogenerate is good but not infallible (e.g. it won't always catch
# column renames correctly)
alembic upgrade head

# roll back one migration
alembic downgrade -1
```

`docker-compose up` runs `alembic upgrade head` automatically before
starting the API (see the `backend` service's `command` in
`docker-compose.yml`). Running locally without Docker, run the upgrade
command yourself first.

## Auth (JWT)

- **`app/core/security.py`** — bcrypt password hashing (`passlib`), JWT
  create/decode (`python-jose`). Note the pinned `bcrypt==4.0.1` in
  `requirements.txt` — newer bcrypt releases removed an attribute
  `passlib` 1.7.4 depends on, so don't bump it without checking passlib
  compatibility first.
- **`app/api/routes/auth.py`** — `POST /auth/register`, `POST /auth/login`
  (OAuth2 password flow — login is form-encoded, not JSON; the `username`
  field carries the email).
- **`app/api/deps.py::get_current_user`** — decodes the bearer token and
  loads the `User` from Postgres.
- **`app/api/deps.py::require_self`** — route dependency that 403s unless
  the token's user matches the `{user_id}` path parameter. Every
  `/users/{id}/...` route depends on this.
- Tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (24h by default, see
  `.env.example`). There's no refresh-token flow yet — add one if you want
  shorter-lived access tokens.
- **Before deploying anywhere real**, replace `SECRET_KEY` in `.env` with
  a real random secret (e.g. `openssl rand -hex 32`) — the checked-in
  default is a placeholder only.

### Rate limiting

`/auth/login` and `/auth/register` are rate-limited (`slowapi`, see
`app/core/rate_limit.py`) to blunt brute-force and bot-signup attempts:

- **Login**: 5 attempts/minute per IP → 429 after that
- **Register**: 10 attempts/minute per IP → 429 after that

Limits are keyed by client IP and stored **in-memory**, which is fine for
a single backend instance but won't be shared across replicas if you ever
scale horizontally — switch to Redis-backed storage at that point
(`Limiter(key_func=..., storage_uri="redis://...")`, one-line change).
Both limits are proven with real repeated-request tests in
`tests/test_auth.py`, not just wired up and assumed to work.

## Health checks

- **`GET /api/v1/health`** — liveness only, always `{"status": "ok"}` if
  the process is up. Doesn't tell you anything about Neo4j/Postgres.
- **`GET /api/v1/health/ready`** — readiness: actually pings both Neo4j
  and Postgres and reports per-service status. Use this one for demo
  sanity checks or deploy health-check config, not `/health`.

## Error handling

`app/core/error_handlers.py` registers global handlers so DB/driver
failures return clean JSON (e.g. `{"detail": "..."}` with an appropriate
status code) instead of leaking a raw Python stack trace as a 500 —
covers Neo4j connection loss (503), bad Cypher (400), Postgres integrity
errors (409), general Postgres unavailability (503), and a catch-all for
anything else unhandled (500, generic message, real exception logged
server-side only).

## Security audit notes

A real audit pass was run on this codebase (not just eyeballing it) —
`pyflakes` for dead code, `bandit` for security anti-patterns, and
`pip-audit` for known CVEs in dependencies. Worth knowing what was found
and what's still open:

**Fixed:**
- `DEBUG` used to default to `True`, which — combined with FastAPI's
  debug mode — meant any unhandled exception rendered a full HTML stack
  trace **to the client** unless someone explicitly set `DEBUG=false`
  before deploying. Now defaults to `False`; `.env.example` explicitly
  sets `true` for local dev.
- Added a catch-all exception handler as a safety net for any exception
  type not explicitly enumerated in `error_handlers.py` — always returns
  a generic message to the client, always logs the real exception
  server-side.
- No password strength validation existed — `UserCreate` accepted any
  string, including empty. Added `min_length=8, max_length=128`.
- `get_progress`/`list_bookmarks` had no result limit, unlike
  `get_history` which already paginated — now consistent (default 200,
  max 500).
- A connection-leak risk in `/health/ready` (was hijacking a FastAPI
  dependency generator outside its intended context) — fixed to use the
  session factory directly.
- Dependency versions bumped to patched releases: `python-jose`
  (3.3.0→3.4.0, was carrying a **critical 9.3 CVSS algorithm-confusion
  vulnerability**), `fastapi`/`starlette` (pulled in multiple DoS fixes),
  `python-multipart`, `python-dotenv`, `pytest`/`pytest-asyncio`.

**Known, accepted (not silently ignored):**
- `pyasn1` and `ecdsa` — both transitive dependencies of `python-jose`,
  both still carry known advisories, and both are **pinned below their
  latest patched version on purpose**: `python-jose==3.4.0` declares a
  hard constraint of `pyasn1<0.5.0`, so installing a newer `pyasn1`
  creates an unreproducible, conflicting dependency tree (verified this
  directly — pip flags the conflict). Since this API only uses HS256
  (HMAC, no ASN.1/elliptic-curve math involved), the vulnerable code
  paths in both packages are never actually exercised — but if you ever
  add RS256/ES256 support, revisit this.
- **CORS defaults to `allow_origins=["*"]` with `allow_credentials=True`**
  — convenient for local dev, but restrict `ALLOWED_ORIGINS` in `.env` to
  your actual frontend's origin(s) before deploying anywhere real. Left
  as-is rather than silently changed, since tightening it would break
  local dev without a frontend origin configured yet.
- **Rate limiting is IP-based via `request.client.host`** (see
  `app/core/rate_limit.py`), which will see the wrong IP (or the same IP
  for every user) behind any reverse proxy/load balancer. Needs
  proxy-aware configuration (trusted `X-Forwarded-For` handling) before
  a real production deployment behind Nginx/a cloud load balancer.

## Tests

```bash
pytest          # runs all 39 tests
pytest -v       # verbose, see each test name
```

- **`tests/test_auth.py`**, **`tests/test_users.py`** — real integration
  tests against an actual (SQLite, via `aiosqlite`) async database. These
  exercise real logic: registration, login, password verification, the
  `require_self` 403 check, knowledge-score upsert/status derivation,
  bookmarks CRUD.
- **`tests/test_graph_and_search.py`** — Neo4j-backed routes can't hit a
  real Neo4j instance in this environment, so these use
  `app.dependency_overrides` with in-memory stub services (see the file
  for the stub implementations). This still exercises real route logic —
  validation, status codes, response shaping — just not real Cypher. If
  you get a Neo4j test instance running in CI, add true integration tests
  alongside these.
- **`tests/conftest.py`** — shared fixtures; `client` spins up a fresh
  SQLite-backed app per test (schema via `create_all`, not Alembic — see
  the comment in the fixture for why), `authed_client` additionally
  registers+logs in a user and returns `(client, user_id, auth_headers)`.

## Pushing to your GitHub repo

```bash
cd backend
git init                      # skip if this folder is already a git repo
git remote add origin <your-repo-url>   # skip if remote already set
git add .
git commit -m "Add FastAPI + Neo4j backend scaffold"
git branch -M main
git push -u origin main
```
