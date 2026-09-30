# graphdesign_app — basic AuraDB viewer

Simple Streamlit page (no sidebar). Connects to AuraDB and runs search + algorithms.

## Setup (venv only, from repo root)

```bash
./venv/bin/pip install -r graphdesign_app/requirements.txt
./venv/bin/streamlit run graphdesign_app/app.py
```

## Credentials

Copy and fill:

```bash
cp graphdesign_app/.env.example graphdesign_app/.env
```

```
NEO4J_URI=neo4j+s://<your-id>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=<your-password>
NEO4J_DATABASE=neo4j
```

`.env` is gitignored.

## Use

1. Paste credentials up top, click Connect.
2. Type entity, pick algorithm, click Run.
3. Read results list, path text, graph plot + edge table.
4. Shortest-Path also shows ordered learning-path steps with relations.

## Full DB rebuild (makes the web)

Uploading with raw names rebuilds disconnected stars — use canonical ingest:

```bash
./venv/bin/python graphdesign_app/build.py /path/to/wikipedia_triples.xlsx
```

Works on refined or original xlsx. Nodes are created from canonical names
(lowercase, determiners stripped) so triples share nodes; raw text stays in
`n.display`, evidence/confidence on the edge. Search inputs are
canonicalized automatically, so `Algiers` finds node `algiers`.

## Extraction (refined notebook)

`wikipedia_triple_extraction_refined.ipynb` is a light tune-up of
`GRAPH-DESIGN/wikipedia_triple_extraction_pipeline (1).ipynb` (which is
never modified). Run it yourself in Colab/Jupyter — it needs HF + spaCy
downloads. Changes: canonical keys strip leading determiners so triples
link into a web, pronoun-only phrases dropped, phrases capped at
`MAX_PHRASE_TOKENS`, generic `be` downranked, triples below
`MIN_CONFIDENCE` removed. Pipeline shape (dedup key, self-loop skip,
per-article cap, export rename, sequential loop) is unchanged.
Upload the exported xlsx with `build.py` above (not the raw Phase-2 cells).
