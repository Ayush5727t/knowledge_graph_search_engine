"""Streamlit workbench for loading, debugging, inspecting, and exporting data."""
import io
from datetime import datetime

import streamlit as st

import config
from dataset_loader import load_sample_articles
from nlp_model import environment_status, get_nlp
from pipeline import build_export_df, quality_report, run_pipeline


st.set_page_config(page_title="KnowledgeGraph Search Engine", page_icon="KG", layout="wide")


def initialise_state():
    defaults = {
        "dfs": None,
        "report": None,
        "run_meta": None,
        "run_error": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def metric_row(report):
    values = [
        ("Articles", report["articles"]),
        ("Sentences", report["sentences"]),
        ("Entities", report["entities"]),
        ("Refined triples", report["refined_triples"]),
        ("Avg confidence", report["avg_confidence"]),
    ]
    columns = st.columns(len(values))
    for column, (label, value) in zip(columns, values):
        column.metric(label, value)


def run_workflow(dataset_name, dataset_config, max_articles, max_triples):
    st.session_state.run_error = None
    try:
        nlp = get_nlp()
        with st.status("Preparing workspace", expanded=True) as status:
            st.write("Loading a streaming dataset sample...")
            articles = load_sample_articles(dataset_name, dataset_config, max_articles)
            st.write(f"Loaded {len(articles)} article(s).")
            progress = st.progress(0, text="Processing articles...")

            def update_progress(fraction):
                progress.progress(
                    min(max(fraction, 0.0), 1.0),
                    text=f"Processing article {round(fraction * len(articles))} of {len(articles)}",
                )

            dfs = run_pipeline(articles, nlp, max_triples, progress_cb=update_progress)
            progress.empty()
            status.update(label="Run complete", state="complete")
        st.session_state.dfs = dfs
        st.session_state.report = quality_report(dfs)
        st.session_state.run_meta = {
            "completed": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dataset": f"{dataset_name} / {dataset_config}",
            "articles": len(articles),
        }
    except Exception as error:
        st.session_state.run_error = str(error)


initialise_state()

with st.sidebar:
    st.title("KnowledgeGraph Search Engine")
    st.caption("Search, inspect, and debug the knowledge-graph pipeline")
    st.divider()
    st.subheader("Run controls")
    dataset_name = st.text_input("Dataset", value=config.DATASET_NAME)
    dataset_config = st.text_input("Configuration", value=config.DATASET_CONFIG)
    max_articles = st.slider("Articles to sample", 1, 200, min(config.MAX_ARTICLES, 20))
    max_triples = st.slider("Triples per article", 5, 100, config.MAX_TRIPLES_PER_ARTICLE)
    run_btn = st.button("Run workflow", type="primary", use_container_width=True)
    if st.button("Clear run", use_container_width=True):
        st.session_state.dfs = None
        st.session_state.report = None
        st.session_state.run_meta = None
        st.session_state.run_error = None
        st.rerun()
    st.divider()
    st.caption("Start with 2-5 articles while debugging network, parsing, or extraction behavior.")

if run_btn:
    run_workflow(dataset_name, dataset_config, max_articles, max_triples)

st.title("KnowledgeGraph Search Engine")
st.caption("Extraction is one component of the search engine: load data, inspect pipeline stages, investigate quality, and export results.")

if st.session_state.run_error:
    st.error(st.session_state.run_error)
    with st.expander("What to check"):
        st.write("Install the app dependencies in the active environment, then run the workflow again.")
        st.code(f"python -m pip install -r triple_extraction_app/requirements.txt\npython -m spacy download {environment_status()['model_name']}")

dfs = st.session_state.dfs
report = st.session_state.report
overview, inspect, export, diagnostics = st.tabs(["Overview", "Inspect data", "Export", "Diagnostics"])

with overview:
    if report is None:
        st.info("No run yet. Configure a small sample in the sidebar and run the workflow to populate the workbench.")
        st.subheader("Workflow")
        st.write("Dataset sample -> cleaned text -> linguistic annotations -> candidate relations -> refined graph edges")
    else:
        if st.session_state.run_meta:
            st.caption(
                f"Last run: {st.session_state.run_meta['completed']} | "
                f"{st.session_state.run_meta['dataset']} | {st.session_state.run_meta['articles']} article(s)"
            )
        metric_row(report)
        left, right = st.columns([1.2, 1])
        with left:
            st.subheader("Run health")
            st.progress(min(report["refined_triples"] / max(report["raw_triples"], 1), 1.0), text="Candidate triples retained")
            st.write(f"{report['removed']} candidate triple(s) removed during refinement.")
        with right:
            st.subheader("What is available")
            st.write("Articles, sentences, entities, tokens, raw triples, refined triples, and cleaned text previews.")

with inspect:
    if dfs is None:
        st.info("Run the workflow to inspect pipeline output.")
    else:
        table_names = {
            "Articles": "articles",
            "Sentences": "sentences",
            "Entities": "entities",
            "Tokens": "tokens",
            "Raw triples": "raw_triples",
            "Refined triples": "refined_triples",
        }
        selected = st.selectbox("Pipeline stage", list(table_names))
        selected_df = dfs[table_names[selected]]
        st.caption(f"{selected}: {selected_df.shape[0]} rows x {selected_df.shape[1]} columns")
        st.dataframe(selected_df.head(250), use_container_width=True, hide_index=True)
        if selected == "Articles" and not selected_df.empty:
            article = st.selectbox("Text preview", selected_df["title"].tolist())
            text = selected_df.loc[selected_df["title"] == article, "cleaned_text"].iloc[0]
            st.text_area("Cleaned article text", text, height=220)

with export:
    if dfs is None:
        st.info("Run the workflow before exporting.")
    else:
        export_df = build_export_df(dfs["refined_triples"])
        st.subheader("Refined graph edges")
        st.dataframe(export_df.head(100), use_container_width=True, hide_index=True)
        csv_bytes = export_df.to_csv(index=False).encode("utf-8")
        xlsx_buffer = io.BytesIO()
        export_df.to_excel(xlsx_buffer, index=False)
        config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        export_df.to_csv(config.OUTPUT_CSV, index=False)
        export_df.to_excel(config.OUTPUT_XLSX, index=False)
        st.caption(f"Saved the latest files to {config.OUTPUT_DIR}")
        csv_col, xlsx_col = st.columns(2)
        csv_col.download_button("Download CSV", csv_bytes, "knowledge_graph_edges.csv", "text/csv", use_container_width=True)
        xlsx_col.download_button(
            "Download XLSX", xlsx_buffer.getvalue(), "knowledge_graph_edges.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True,
        )

with diagnostics:
    st.subheader("Environment")
    status = environment_status()
    d1, d2, d3 = st.columns(3)
    d1.metric("spaCy", status["spaCy"])
    d2.metric("Language model", status["model"])
    d3.metric("Dataset", "Configured" if dataset_name and dataset_config else "Incomplete")
    st.write("The language model is installed automatically on the first workflow run when the active environment has network access.")
    st.code(f"{__import__('sys').executable} -m spacy download {status['model_name']}")
    if dfs is not None:
        st.subheader("Current run details")
        st.json(st.session_state.run_meta)
