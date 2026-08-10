# Knowledge Graph & Traversal Evaluation — Summary

## Key Finding

The current system’s biggest problem is **graph quality, not traversal algorithms**.

### 1. Graph Construction Problem

The extracted triples contain noisy and overly long entities.

**Bad:**

```text
The capital and largest city
→ RELATION →
Algiers located in the far north on the Mediterranean coast
```

**Desired:**

```text
Algiers
→ LOCATED_ON →
Mediterranean coast
```

This causes valid answers to be missing from the graph.

**Example:**\
For *“Where is Algiers located?”*, every traversal returned no result even though `Mediterranean coast` was expected.

### 2. Traversal Results

The best measured method was **Directed**:

| Method   |        F1 | Avg. Time |
| -------- | --------: | --------: |
| Directed | **0.058** |    0.296s |
| Combined |     0.051 |    0.761s |
| 2-Hop    |     0.046 |    0.350s |
| BFS      |     0.046 |    0.538s |
| DFS      |     0.046 |    3.292s |
| 1-Hop    |     0.042 |    0.348s |
| Exact    |     0.000 |    0.351s |
| Reverse  |     0.000 |    0.297s |

However, these scores **should not yet be treated as a definitive ranking**, because the graph itself is noisy.

### 3. Evidence of Partial Success

For:

```text
What can disabled people use?
Expected: assistive technology
```

1-Hop, Directed, and Combined successfully retrieve `assistive technology`.\
But 2-Hop/BFS/DFS also retrieve dozens of unrelated entities, showing poor precision.

### 4. Evaluation Issues

`Shortest Path` and `Relationship Filtered` are currently marked as errors when their required `target` or `relation` is missing. These should be **N/A**, not failed experiments.

### Final Conclusion

```text
Improve NLP extraction
        ↓
Clean entity boundaries
        ↓
Canonicalize entities
        ↓
Improve relation extraction
        ↓
Validate/filter triples
        ↓
Rebuild Neo4j graph
        ↓
Then benchmark BFS / DFS / 1-Hop / 2-Hop / Directed
```

&#x20;Fix the graph itself
