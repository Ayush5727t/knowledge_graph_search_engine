# Wikipedia Triple Pipeline — Benchmark & Quality Summary

Source: `wikipedia_triple_extraction_pipeline (1).ipynb`

---

## Pipeline Scale
- Articles processed: **101**
- Refined triples: **4,425** (capped at 50/article)
- Average triple confidence: **0.668**
- Inter-node (linked-subject) relations: **581**

## Quality Metrics
- Top relations: `be` (642), `have` (137), `be_in` (77), `include` (72), `use` (58)
- Dedup key: `(subject_canonical, relation, object_canonical)` — best confidence kept
- Negative controls (e.g. Algiers → frozen wasteland) correctly rejected

## Traversal Benchmarks (target: Algiers → locate_on → Mediterranean coast)
| Method | Found | Time |
|---|---|---|
| Directed | True | 0.000006 s |
| 1-Hop | True | 0.000003 s |
| 2-Hop | False | 0.000005 s |
| BFS | True | 0.000016 s |
| DFS | True | 0.000006 s |

## Retrieval Metrics (Gold set = 5; Negatives = 3)
| Method | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|
| Directed | 0.83 | 0.90 | 0.84 | 0.86 |
| BFS | 0.83 | 0.90 | 0.84 | 0.86 |
| DFS | 0.83 | 0.90 | 0.84 | 0.86 |

- Classification (Directed): macro avg precision 0.88, recall 0.88, F1 0.86
- Multi-example recall (Directed/BFS/DFS): **4/5 hits = 0.80**

## Complex Query Feedback
- Simple query (`Algiers` + `locate`): ✅ returns `the Mediterranean coast` with evidence sentence
- Complex multi-relation (`Alabama`): ✅ returns 19 relations (identity, borders, history, culture)
- 10-query suite: hits on `Algeria`, `Achilles`, `French`, `Albedo`, `Humans`; misses on `Tennessee`, `Deep South`, `Mediterranean` (not in sample slice); `Cotton` relation mismatch (`be` missing)

## Key Issues / Observations
- `2-Hop` fails for target pair because object (`the mediterranean coast`) is not a known subject node — limits multi-hop retrieval
- `be` dominates relation distribution (14.5%); some subjects return noisy expansions (`who` / `themselves`)
- Average confidence 0.668 indicates moderate noise — scoring boosts recognized entities (+0.15 each) but long phrases penalized (-0.1)
- Visualization (pyvis/networkx) renders sub-graphs interactively; BFS/DFS discovery paths color-coded by step

---
