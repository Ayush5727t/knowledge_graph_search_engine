# Copilot Instructions for This Repository

## Current repository state
- This repository currently contains project-planning documents only (`project_plan.md`, `phase_1.txt`, `phase_order_plan.txt`, `full_outline.txt`, `Phase 1 -additional arch.txt`).
- There is no application source code yet and no build/test/lint configuration files in the repo.

## Build, test, and lint commands
- No build, test, lint, or single-test commands are defined in this repository yet.
- When implementation begins, add the canonical commands here and include at least one targeted/single-test command for the chosen test runner.

## High-level architecture (planned)
The planned system flow across documents is:

```text
Raw Text
  -> Text Preprocessing
  -> Entity Extraction
  -> Relation Extraction
  -> Graph Construction
  -> Neo4j
  -> Graph Search Engine + Graph Algorithms (BFS/DFS/Topological Sort/Shortest Path)
  -> FastAPI Backend
  -> React UI
```

Planned backend responsibilities are split into:
- Graph and Cypher layer (ontology/schema, graph modeling, graph queries)
- NLP/search processing layer (preprocessing, extraction, traversal/ranking)
- UI/integration layer (frontend, auth, dashboard/history integration)

Additional architecture intent documented in `full_outline.txt`:
- Keep concept relationships in Neo4j.
- Keep user/history/session-style data in a relational store (PostgreSQL) when user modeling features are implemented.

## Key conventions specific to this repo
1. **Phase-first delivery model**
   - Follow the documented phase order. Phase 1 is design-only and must produce a complete blueprint before implementation.
   - Treat personalization/user-knowledge features as future scope unless explicitly moved into active phases.

2. **Schema-before-implementation**
   - Define node types, relationship types, and node/edge properties before building ingestion/import code.
   - Keep initial schema compact (minimal node types and a small fixed relation set such as `PREREQUISITE`, `RELATED_TO`, `PART_OF`, `HAS_RESOURCE` / `MENTIONS` depending on finalized schema docs).

3. **Hybrid extraction strategy (preferred in planning docs)**
   - Prefer a hybrid approach over fully automatic relation extraction in early implementation:
     - spaCy for sentence splitting/tokenization/dependency parsing
     - rule-based mapping from verbs/patterns to allowed relationship types
     - ontology/schema validation before writing nodes/edges to Neo4j

4. **Algorithm-role mapping is explicit**
   - Preserve documented usage:
     - BFS: nearby concepts
     - DFS: concept exploration
     - Topological Sort: prerequisite/learning order
     - Shortest Path: best concept path

5. **Team ownership boundaries are part of the plan**
   - Member 1: Graph/Neo4j/Cypher/algorithms
   - Member 2: Backend + NLP/search pipeline
   - Member 3: Frontend/integration/auth/dashboard/history
   - Keep task suggestions aligned to these ownership lines unless the user asks to rebalance.

## Primary source documents
- `project_plan.md` (most up-to-date consolidated plan)
- `Phase 1 -additional arch.txt` (detailed Phase 1 design guidance)
- `phase_order_plan.txt`
- `phase_1.txt`
- `full_outline.txt`
