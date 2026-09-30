# Demo Script — Knowledge Graph Viewer

Live database: AuraDB, 2824 nodes, 1972 edges (`:Entity` + `:RELATION`).
Type all names exactly lowercase — matching is case-sensitive.

## Demo 1 — Clean fan-out (Directed)

- Entity: `altruism`
- Algorithm: `Directed`
- Returns 4 nodes: `welfare of other people`, `behavior`, `relationships`,
  `simple terms`, plus the graph plot and edge table.
- Best opener — guaranteed clean results.

## Demo 2 — Learning path (Shortest-Path)

- Entity: `rand`
- Target: `fountainhead and political activism`
- Returns the chain
  `rand --become--> 1940s --become--> fountainhead and political activism`,
  rendered as numbered steps.
- Best "webbed path" moment.

## Demo 3 — The web (BFS, depth 2)

- Entity: `alabama`
- Algorithm: `BFS`, depth slider `2`
- Returns a visible web: `part of the deep south`, `american civil war`,
  `major producer of cotton`, `decades of economic hardship`, and more.
- Use this one for the graph plot showcase.

## Demo 4 — Geography facts (1-Hop)

- Entity: `algeria`
- Algorithm: `1-Hop`
- Returns `regional power in north africa`, `population of 44 million`,
  `5 july 1962`, and more.

## Presenting order

1. Demo 1 (clean results), 2. Demo 2 (path steps), 3. Demo 3 (graph web).
   Skip Demo 4 if short on time.

## Known data caveats

Some pronoun nodes (`her`, `them`) remain — they come from the pre-filter
data load. Rebuilding with `wikipedia_triple_extraction_refined.ipynb` +
`build.py` removes them.
