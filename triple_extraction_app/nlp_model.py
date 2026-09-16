"""spaCy model loading and environment diagnostics."""
import spacy
import streamlit as st

MODEL_NAME = "en_core_web_sm"


@st.cache_resource
def get_nlp(auto_install: bool = True):
    """Load the configured model, installing it once when it is missing."""
    try:
        return spacy.load(MODEL_NAME)
    except OSError as e:
        if not auto_install:
            raise RuntimeError(f"spaCy model '{MODEL_NAME}' is not installed.") from e

        try:
            from spacy.cli import download

            download(MODEL_NAME)
            return spacy.load(MODEL_NAME)
        except Exception as install_error:
            raise RuntimeError(
                f"spaCy model '{MODEL_NAME}' is unavailable and could not be installed. "
                f"Run '{__import__('sys').executable} -m spacy download {MODEL_NAME}' "
                "once, then retry."
            ) from install_error


def environment_status() -> dict:
    """Return lightweight checks used by the diagnostics view."""
    return {
        "spaCy": spacy.__version__,
        "model": "Ready" if spacy.util.is_package(MODEL_NAME) else "Missing",
        "model_name": MODEL_NAME,
    }
