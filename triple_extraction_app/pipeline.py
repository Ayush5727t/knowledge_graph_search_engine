"""Exact port of notebook cells 5-7: cleaning, linguistic helpers, process_article.

No backend imports. Pure spaCy + regex logic, identical to the notebook.
"""
import html
import re

import pandas as pd


# ============================================================
# 5) TEXT CLEANING (notebook cell verbatim)
# ============================================================

def clean_text(text: str) -> str:
    """
    Clean Wikipedia text before NLP.
    Steps:
    - decode HTML entities
    - remove references
    - remove HTML tags
    - remove templates
    - simplify wiki links
    - normalize whitespace
    """
    if not isinstance(text, str):
        return ""

    text = html.unescape(text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\{\{.*?\}\}", " ", text, flags=re.DOTALL)
    text = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_text(text: str) -> str:
    """Normalize for display and storage."""
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text.strip())


def canonicalize(text: str) -> str:
    """Lowercase stable key for deduplication."""
    return normalize_text(text).lower()


# ============================================================
# 6) LINGUISTIC HELPERS (notebook cell verbatim)
# ============================================================

def expand_phrase(token) -> str:
    """
    Expand a token into a phrase using its subtree.
    This often recovers multiword entities better than token-level extraction.
    """
    tokens = sorted(list(token.subtree), key=lambda t: t.i)
    phrase = " ".join(t.text for t in tokens if not t.is_punct and not t.is_space)
    return normalize_text(phrase)


def score_triple(subject: str, relation: str, object_: str, sentence: str, entity_map: dict) -> float:
    """
    Transparent baseline confidence score.
    This is heuristic, not learned.
    """
    score = 0.70

    if canonicalize(subject) in entity_map:
        score += 0.10
    if canonicalize(object_) in entity_map:
        score += 0.10
    if len(sentence) > 60:
        score += 0.03
    if relation:
        score += 0.02

    return round(min(score, 0.99), 2)


# ============================================================
# 7) PROCESS A SINGLE ARTICLE (notebook cell verbatim,
#    except nlp + max_triples passed as args for Streamlit caching)
# ============================================================

def process_article(article: dict, nlp, max_triples_per_article: int = 50) -> dict:
    """
    Process a Wikipedia article and return:
    - metadata
    - cleaned text
    - sentence rows
    - token rows
    - entity rows
    - raw triples
    - refined triples
    """
    article_id = str(article.get("id", ""))
    title = article.get("title", "")
    url = article.get("url", "")
    text = article.get("text", "")

    cleaned = clean_text(text)
    doc = nlp(cleaned)

    # -----------------------------
    # Sentence extraction
    # -----------------------------
    sentences = []
    for sent_id, sent in enumerate(doc.sents):
        sentences.append({
            "sentence_id": sent_id,
            "text": sent.text.strip(),
            "start_char": sent.start_char,
            "end_char": sent.end_char,
        })

    # -----------------------------
    # Entity extraction
    # -----------------------------
    entity_rows = []
    entity_map = {}

    for ent in doc.ents:
        original = normalize_text(ent.text)
        canonical = canonicalize(ent.text)

        entity_rows.append({
            "entity": original,
            "canonical": canonical,
            "label": ent.label_,
            "start_char": ent.start_char,
            "end_char": ent.end_char,
        })

        if canonical not in entity_map:
            entity_map[canonical] = {
                "name": original,
                "label": ent.label_,
            }

    # -----------------------------
    # Token view for debugging / inspection
    # -----------------------------
    token_rows = []
    for token in doc:
        if token.is_space:
            continue
        token_rows.append({
            "token": token.text,
            "lemma": token.lemma_,
            "pos": token.pos_,
            "tag": token.tag_,
            "dep": token.dep_,
            "head": token.head.text,
            "is_stop": token.is_stop,
            "is_punct": token.is_punct,
            "start_char": token.idx,
            "end_char": token.idx + len(token.text),
        })

    # -----------------------------
    # Stopword-filtered content tokens
    # IMPORTANT: do not use this filtered view for parsing.
    # -----------------------------
    content_tokens = [
        token.lemma_.lower()
        for token in doc
        if not token.is_stop and not token.is_punct and not token.is_space
    ]

    # -----------------------------
    # Baseline relation extraction
    # -----------------------------
    raw_triples = []

    for sent_id, sent in enumerate(doc.sents):
        for token in sent:

            # Focus on verbs / auxiliaries as relation anchors.
            if token.pos_ not in ("VERB", "AUX"):
                continue

            # Subjects attached to the verb
            subjects = [
                child for child in token.children
                if child.dep_ in ("nsubj", "nsubjpass", "csubj")
            ]

            # Direct objects / attributes
            objects = [
                child for child in token.children
                if child.dep_ in ("dobj", "attr", "oprd", "dative")
            ]

            # Prepositional objects
            for child in token.children:
                if child.dep_ == "prep":
                    for pobj in child.children:
                        if pobj.dep_ == "pobj":
                            objects.append(pobj)

            for subject in subjects:
                for obj in objects:
                    subject_text = expand_phrase(subject)
                    object_text = expand_phrase(obj)

                    if not subject_text or not object_text:
                        continue

                    raw_triples.append({
                        "sentence_id": sent_id,
                        "subject": subject_text,
                        "relation": token.lemma_.lower(),
                        "object": object_text,
                        "sentence": sent.text.strip(),
                        "subject_canonical": canonicalize(subject_text),
                        "object_canonical": canonicalize(object_text),
                        "start_char": sent.start_char,
                        "end_char": sent.end_char,
                    })

    # -----------------------------
    # Refinement: canonicalization + deduplication + confidence
    # -----------------------------
    refined = {}

    for triple in raw_triples:
        subject = triple["subject_canonical"]
        relation = triple["relation"].strip().lower()
        object_ = triple["object_canonical"]

        if not subject or not relation or not object_:
            continue
        if subject == object_:
            continue

        key = (subject, relation, object_)

        triple["confidence"] = score_triple(
            triple["subject"],
            triple["relation"],
            triple["object"],
            triple["sentence"],
            entity_map
        )

        if key not in refined or triple["confidence"] > refined[key]["confidence"]:
            refined[key] = triple

    refined_triples = list(refined.values())[:max_triples_per_article]

    return {
        "article_id": article_id,
        "title": title,
        "url": url,
        "cleaned_text": cleaned,
        "sentences": sentences,
        "entities": entity_rows,
        "entity_map": entity_map,
        "tokens": token_rows,
        "content_tokens": content_tokens,
        "raw_triples": raw_triples,
        "refined_triples": refined_triples,
    }


# ============================================================
# 8) RUN PIPELINE IN BATCHES (notebook cell verbatim logic,
#    sequential loop — nlp.pipe() NOT used because
#    process_article() calls nlp() internally)
# ============================================================

def run_pipeline(sample_articles, nlp, max_triples_per_article: int = 50, progress_cb=None):
    """Process articles sequentially, return 6 DataFrames (notebook cell 8)."""
    all_articles = []
    all_sentences = []
    all_entities = []
    all_tokens = []
    all_raw_triples = []
    all_refined_triples = []

    for i, article in enumerate(sample_articles):
        result = process_article(article, nlp, max_triples_per_article)

        all_articles.append({
            "article_id": result["article_id"],
            "title": result["title"],
            "url": result["url"],
            "cleaned_text": result["cleaned_text"],
        })

        all_sentences.extend([
            {
                "article_id": result["article_id"],
                "title": result["title"],
                **s
            }
            for s in result["sentences"]
        ])

        all_entities.extend([
            {
                "article_id": result["article_id"],
                "title": result["title"],
                **e
            }
            for e in result["entities"]
        ])

        all_tokens.extend([
            {
                "article_id": result["article_id"],
                "title": result["title"],
                **t
            }
            for t in result["tokens"]
        ])

        all_raw_triples.extend([
            {
                "article_id": result["article_id"],
                "title": result["title"],
                **t
            }
            for t in result["raw_triples"]
        ])

        all_refined_triples.extend([
            {
                "article_id": result["article_id"],
                "title": result["title"],
                **t
            }
            for t in result["refined_triples"]
        ])

        if progress_cb is not None:
            progress_cb((i + 1) / max(len(sample_articles), 1))

    articles_df = pd.DataFrame(all_articles)
    sentences_df = pd.DataFrame(all_sentences)
    entities_df = pd.DataFrame(all_entities)
    tokens_df = pd.DataFrame(all_tokens)
    raw_triples_df = pd.DataFrame(all_raw_triples)
    refined_triples_df = pd.DataFrame(all_refined_triples)

    return {
        "articles": articles_df,
        "sentences": sentences_df,
        "entities": entities_df,
        "tokens": tokens_df,
        "raw_triples": raw_triples_df,
        "refined_triples": refined_triples_df,
    }


def quality_report(dfs: dict) -> dict:
    """Notebook cell 10: quality report."""
    articles_df = dfs["articles"]
    sentences_df = dfs["sentences"]
    entities_df = dfs["entities"]
    raw_triples_df = dfs["raw_triples"]
    refined_triples_df = dfs["refined_triples"]

    if len(refined_triples_df) > 0:
        duplicate_count = len(raw_triples_df) - len(refined_triples_df)
        avg_conf = refined_triples_df["confidence"].mean()
    else:
        duplicate_count = 0
        avg_conf = 0

    return {
        "articles": len(articles_df),
        "sentences": len(sentences_df),
        "entities": len(entities_df),
        "raw_triples": len(raw_triples_df),
        "refined_triples": len(refined_triples_df),
        "removed": int(duplicate_count),
        "avg_confidence": round(float(avg_conf), 3) if len(refined_triples_df) else 0,
    }


def build_export_df(refined_triples_df: pd.DataFrame) -> pd.DataFrame:
    """Notebook cell 11: rename to DB-friendly names (source/target/evidence_sentence)."""
    export_df = refined_triples_df.copy()
    if len(export_df) > 0:
        export_df = export_df.rename(columns={
            "subject": "source",
            "object": "target",
            "sentence": "evidence_sentence"
        })
    return export_df
