"""Dataset loading — notebook cell 4 verbatim. Standalone, no backend."""
from datasets import load_dataset


def load_sample_articles(dataset_name: str, dataset_config: str, max_articles: int):
    """Streaming load, take only a small sample (notebook cell 4)."""
    dataset = load_dataset(
        dataset_name,
        dataset_config,
        split="train",
        streaming=True,
    )
    sample_articles = list(dataset.take(max_articles))
    return sample_articles
