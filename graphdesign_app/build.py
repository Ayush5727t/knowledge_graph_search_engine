"""Upload an xlsx of triples to AuraDB with canonical node names.

This is what turns the graph from disconnected 1-hop stars into a web:
node names are canonical (lowercase, leading determiners stripped), so
"the Mediterranean coast" and "Mediterranean coast" become ONE node that
different triples share. Raw text is kept in n.display; evidence and
confidence live on the edge.

Works with the refined notebook export (subject_canonical/object_canonical)
and the original export (source/target) — both get canonicalized here.

Usage (repo root):
    ./venv/bin/python graphdesign_app/build.py /path/to/wikipedia_triples.xlsx
"""
import sys

import pandas as pd

import config
from db import get_driver, run
from traverse import canon


def load_triples(path):
    df = pd.read_excel(path).fillna("")
    rows = []
    for r in df.to_dict("records"):
        s = r.get("subject_canonical") or r.get("source") or ""
        t = r.get("object_canonical") or r.get("target") or ""
        s, t = canon(s), canon(t)
        rel = str(r.get("relation") or "").strip().lower()
        if not s or not rel or not t or s == t:
            continue
        rows.append({
            "s": s,
            "t": t,
            "rel": rel,
            "s_display": str(r.get("subject") or r.get("source") or s),
            "t_display": str(r.get("object") or r.get("target") or t),
            "evidence": str(r.get("evidence_sentence") or r.get("sentence") or ""),
            "confidence": float(r.get("confidence") or 0),
        })
    best = {}
    for row in rows:
        key = (row["s"], row["rel"], row["t"])
        if key not in best or row["confidence"] > best[key]["confidence"]:
            best[key] = row
    return list(best.values())


def build(driver, database, rows, batch=1000):
    # Nodes before edges (Phase-2 order): MATCH in the edge query needs them.
    nodes = {}
    for r in rows:
        nodes.setdefault(r["s"], r["s_display"])
        nodes.setdefault(r["t"], r["t_display"])
    items = [{"name": n, "display": d} for n, d in nodes.items()]
    for i in range(0, len(items), batch):
        run(driver, database,
            "UNWIND $rows AS row MERGE (n:Entity {name: row.name}) "
            "SET n.display = row.display",
            {"rows": items[i:i + batch]})
    for i in range(0, len(rows), batch):
        run(driver, database,
            "UNWIND $rows AS row "
            "MATCH (a:Entity {name: row.s}) MATCH (b:Entity {name: row.t}) "
            "MERGE (a)-[r:RELATION {name: row.rel}]->(b) "
            "SET r.evidence_sentence = row.evidence, r.confidence = row.confidence",
            {"rows": rows[i:i + batch]})
    return len(nodes), len(rows)


if __name__ == "__main__":
    s = config.get_settings()
    driver = get_driver(s["uri"], s["user"], s["password"])
    rows = load_triples(sys.argv[1])
    n, e = build(driver, s["database"], rows)
    print(f"nodes: {n}, edges: {e}")
