Since we're **feeding raw text**, Phase 1 should focus on **how text becomes a knowledge graph**, not on datasets.

# Phase 1 – Research & System Design

### Goal

Design the complete architecture for converting raw text into a searchable knowledge graph.

---

## 1. Problem Definition

* Define the problem
* Objectives
* Scope and limitations
* Why Knowledge Graphs?

**Deliverable:** Problem statement & objectives.

---

## 2. System Design

Design the end-to-end pipeline.

```text
Raw Text
    ↓
Preprocessing
    ↓
Entity Extraction
    ↓
Relation Extraction
    ↓
Knowledge Graph Builder
    ↓
Neo4j
    ↓
Graph Search
```

**Deliverable:** System architecture diagram.

---

## 3. Knowledge Graph Design

* Define node types
* Define relationships
* Node/edge properties
* Graph schema

**Deliverable:** Knowledge graph schema.

---

## 4. Graph Construction Strategy

Answer:

* How is text preprocessed?
* How are entities extracted?
* How are relationships identified?
* How are duplicate entities resolved?
* How is the graph built?

**Deliverable:** Graph construction workflow.

---

## 5. Search & Algorithms

* Natural language query flow
* Query → Graph traversal
* Where BFS, DFS, Shortest Path, etc. are used
* Decide if semantic search is only an aid, not the primary retrieval method

**Deliverable:** Search pipeline and algorithm mapping.

---

## 6. Technology Stack & Team Division

Finalize:

* FastAPI
* React
* Neo4j
* spaCy / Transformer model
* Cytoscape.js

Split work among the three members.

**Deliverable:** Tech stack and task allocation.

---

## End of Phase 1 Deliverables

* ✅ Problem Statement
* ✅ System Architecture
* ✅ Knowledge Graph Schema
* ✅ Graph Construction Pipeline
* ✅ Search Pipeline
* ✅ Graph Algorithm Design
* ✅ Technology Stack
* ✅ Team Work Division

This is concise but still gives you everything needed before writing a single line of code. Phase 2 can then focus entirely on implementation.


The project is divided into **8 phases**, where each phase builds on the previous one. The goal is to develop the system incrementally, ensuring that every major component is completed and tested before moving forward.

| Phase | Purpose | Main Deliverable |
|-------|---------|------------------|
| **Phase 1 – Foundation** | Convert raw text into a structured knowledge graph. | Text preprocessing, entity & relation extraction, graph schema, Neo4j graph creation. |
| **Phase 2 – Graph Population & Validation** | Improve and validate graph construction. | Better extraction pipeline, duplicate resolution, schema refinement, graph quality checks. |
| **Phase 3 – Query Processing** | Understand user queries. | NLP-based query preprocessing, entity detection, intent identification, Cypher query generation. |
| **Phase 4 – Graph Search Engine** | Retrieve answers from Neo4j. | Search API, Cypher execution, formatted search results, basic ranking. |
| **Phase 5 – Intelligent Retrieval** | Make search smarter. | Graph algorithms (PageRank, shortest path, similarity), query expansion, context-aware retrieval. |
| **Phase 6 – Backend Integration** | Connect all modules into one service. | FastAPI backend, upload pipeline, graph creation endpoint, search endpoint. |
| **Phase 7 – Frontend & Visualization** | Build the user interface. | Web app for uploading documents, searching, and visualizing the knowledge graph. |
| **Phase 8 – Testing & Evaluation** | Measure performance and finalize. | Precision/Recall evaluation, response time analysis, usability testing, documentation, deployment readiness. |
