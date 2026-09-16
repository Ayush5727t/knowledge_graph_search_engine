"""Configuration — exact port of notebook cell 3."""
from pathlib import Path

# Hugging Face Wikipedia dataset:
# https://huggingface.co/datasets/wikimedia/wikipedia
# Canonical: load_dataset("wikimedia/wikipedia", "20231101.en")
DATASET_NAME = "wikimedia/wikipedia"
DATASET_CONFIG = "20231101.en"

# For testing, keep this small.
MAX_ARTICLES = 50

# Limit output size per article to avoid huge sheets.
MAX_TRIPLES_PER_ARTICLE = 50

# Outputs live inside the app folder (notebook used /content/).
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_XLSX = OUTPUT_DIR / "wikipedia_triples.xlsx"
OUTPUT_CSV = OUTPUT_DIR / "wikipedia_triples.csv"
