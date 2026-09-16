# KnowledgeGraph Search Engine

Standalone app surface for the KnowledgeGraph Search Engine.
Extraction is one component, alongside run health, stage inspection,
environment diagnostics, and CSV/XLSX export.

## Setup (only use root venv)

```bash
cd /home/linuxanshu/minor_proj/knowledge_graph_search_engine
./venv/bin/pip install -r triple_extraction_app/requirements.txt
./venv/bin/python -m spacy download en_core_web_sm
```

## Run

```bash
./venv/bin/streamlit run triple_extraction_app/app.py
```

Start with 2–5 articles for debugging, then scale to 50. The first workflow
run also attempts to install `en_core_web_sm` automatically if it is missing
and the environment has network access. If that is blocked, run the download
command above once and retry.

## Files

- `config.py` — dataset + limits + output paths (notebook cell 3)
- `pipeline.py` — cleaning, linguistic helpers, process_article, batch run, quality, export
- `dataset_loader.py` — streaming HF load (notebook cell 4)
- `nlp_model.py` — cached model loader, automatic recovery, and environment checks
- `app.py` — Streamlit workbench with overview, inspection, export, and diagnostics views
- `outputs/` — generated files
