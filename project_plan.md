# Project Plan

## Project Overview
**Title:** Knowledge Graph Based Semantic Search Engine using Graph Algorithms

This project focuses on converting raw text into a structured knowledge graph and enabling semantic search over that graph. The implementation is organized in phases so core graph and search capabilities are completed first, followed by integration and future extension.

**Future Enhancement:** Personalized User Knowledge Graph and Adaptive Learning Paths.

## Phase-Wise Plan

### Phase 1 - Research and System Design (Week 1)
This phase defines the project foundation before implementation starts.  
**Team involvement:** Everyone contributes.

**Deliverables:**
- Problem Statement
- System Architecture
- Knowledge Graph Schema
- Graph Construction Pipeline
- Search Pipeline
- Graph Algorithm Design
- Technology Stack
- Team Work Division

### Phase 2 - Knowledge Graph Construction (Weeks 2-3)
This phase builds the data and graph layer from raw text.

**Member 1:**
- Design ontology
- Define node and relationship types
- Neo4j schema

**Member 2:**
- Text preprocessing
- Entity extraction
- Relation extraction

**Member 3:**
- Graph construction pipeline
- Import graph into Neo4j
- Validate graph quality

### Phase 3 - Backend Development (Weeks 4-5)
This phase implements application logic and backend interfaces.

**Member 1:**
- Search APIs
- Neo4j integration
- Cypher query generation

**Member 2:**
- Query preprocessing
- Graph traversal logic
- Optional semantic query understanding

**Member 3:**
- Authentication
- Database models
- Search history APIs

### Phase 4 - Graph Algorithms (Week 6)
This phase integrates and evaluates graph algorithms for search and recommendation behavior.

**Core algorithms:**
- BFS for nearby concept retrieval
- DFS for concept exploration
- Topological Sort for prerequisite ordering
- Shortest Path for learning route or concept connection

**Optional algorithms:**
- PageRank
- Community Detection
- Node Similarity

### Phase 5 - Frontend (Week 7)
This phase builds user-facing interfaces and visual outputs.

**Member 1:**
- Graph visualization

**Member 2:**
- Search interface
- Results visualization

**Member 3:**
- Dashboard
- Search history
- UI integration

### Phase 6 - Integration and Testing (Week 8)
This phase combines all modules and prepares final output.

**Tasks:**
- Integrate all modules
- Performance evaluation
- Graph algorithm comparison
- Bug fixing
- Documentation
- Final deployment

### Phase 7 - Future Scope (Not Implemented)
Planned future enhancements:
- User Knowledge Graph
- Personalized learning paths
- Knowledge score
- Adaptive recommendations
- AI-assisted explanations

# Team Distribution

| Member | Role | Responsibilities |
|--------|------|------------------|
| **Member 1** | **Graph Engineer** | - Ontology Design<br>- Neo4j Database<br>- Cypher Queries<br>- Graph Algorithms (BFS, DFS, Topological Sort, Shortest Path) |
| **Member 2** | **Backend & NLP** | - FastAPI Backend<br>- Text Preprocessing<br>- Entity Extraction<br>- Relation Extraction<br>- Search Pipeline |
| **Member 3** | **Frontend & Integration** | - Frontend using streamlit<br>- UI/UX Design<br>- Authentication<br>- Graph Visualization<br>- System Integration |

## Phase 1 Plan (Detailed)

Phase 1 is purely design work (no coding). By the end of this phase everyone must have a complete blueprint so Phase 2 can start immediately.

### Overview
Phase 1 is organized into eight steps that together produce the project blueprint: Problem Statement, System Architecture, Knowledge Graph Schema, Graph Construction Pipeline, Search Pipeline, Graph Algorithm Mapping, Technology Stack, and Team Work Division. Each step has clear outputs.

---

### Step 1: Problem Statement
Goal: Precisely state what the project solves.

Work:
- Describe existing search limitations
- Explain why knowledge graphs and graph algorithms are appropriate
- State objectives, scope, and future scope (User-aware graph)

Output: Problem Statement document (1–2 pages).

---

### Step 2: System Architecture
Goal: Design complete system flow and component interactions.

Work:
- Create an architecture diagram showing data and control flow, e.g.:

```text
Raw Text
    ↓
Text Preprocessing
    ↓
Entity Extraction
    ↓
Relation Extraction
    ↓
Graph Construction
    ↓
Neo4j
    ↓
Graph Search Engine
    ↓
FastAPI Backend
    ↓
React UI
```

- Decide components, inputs/outputs, and inter-module communication

Output: Architecture diagram.

---

### Step 3: Knowledge Graph Schema
Goal: Design the graph (node types, relationships, properties) before any import.

Work:
- Define node types (e.g., Topic, Concept, Entity, Resource)
- Define relationship types (PREREQUISITE, RELATED_TO, PART_OF, MENTIONS, HAS_RESOURCE)
- Specify node/edge properties (id, name, description, domain, etc.)
- Draw the schema (example: Programming → HAS_TOPIC → Python → PREREQUISITE → Functions)

Output: Graph schema document and diagram.

---

### Step 4: Graph Construction Pipeline
Goal: Specify how raw text becomes nodes and edges in Neo4j.

Canonical pipeline:

```text
Raw Text
    ↓
Cleaning (HTML, noise removal)
    ↓
Sentence Splitting
    ↓
Tokenization
    ↓
POS Tagging
    ↓
Named Entity / Concept Extraction
    ↓
Relation Extraction
    ↓
Node Creation
    ↓
Edge Creation
    ↓
Neo4j Import
```

For each stage decide: input, output, and tooling. Example mapping:

| Step                | Tool                 |
| ------------------- | -------------------- |
| Cleaning            | Python               |
| Sentence Splitting  | spaCy                |
| Tokenization / POS  | spaCy                |
| NER / Concept extr. | spaCy / EntityRuler  |
| Relation Extraction | spaCy / Transformers |
| Graph Storage       | Neo4j                |

Output: Graph construction pipeline document and step-by-step responsibilities.

Note: The file provides a recommended hybrid approach: use spaCy for segmentation and dependency parsing, rule-based relation extraction with verb→relation mapping (e.g., "requires" → PREREQUISITE), and ontology validation before insertion to reduce noise.

---

### Step 5: Search Pipeline
Goal: Define how user queries are processed and turned into graph traversals and results.

Work:
- Diagram the flow:

```text
User Query
    ↓
Preprocess (normalize, synonyms)
    ↓
Find Matching Node(s)
    ↓
Traverse Graph (BFS/DFS/multi-hop)
    ↓
Apply Algorithms (Shortest Path, Topological Sort where applicable)
    ↓
Rank Results
    ↓
Display
```

- Decide handling for: exact matches, synonyms, multi-hop traversal, ranking strategy, and whether to use semantic matching versus structural matching.

Output: Search pipeline diagram and decision matrix.

---

### Step 6: Graph Algorithm Design
Goal: Specify which algorithm is used where and why.

Algorithm mapping (as provided):

| Algorithm        | Purpose                    |
| ---------------- | -------------------------- |
| BFS              | Find nearby concepts       |
| DFS              | Explore related concepts   |
| Topological Sort | Learning order / prerequisites |
| Shortest Path    | Best path between concepts |

Include examples showing traversal direction and expected outputs (e.g., using Variables → Functions → Classes). Output: Algorithm mapping document.

---

### Step 7: Technology Stack
Goal: Finalize tools for each component.

Provided stack:

| Component       | Technology |
| --------------- | ---------- |
| Frontend        | React      |
| Backend         | FastAPI    |
| Graph DB        | Neo4j      |
| NLP             | spaCy      |
| Language        | Python     |
| Authentication  | JWT        |
| API Testing     | Postman    |
| Version Control | GitHub     |

Output: Technology stack table and rationale.

---

### Step 8: Team Work Division and Repo Setup
Goal: Assign ownership, branches, and milestones.

Work:
- Assign responsibilities: Member 1 → Graph, Member 2 → Backend+NLP, Member 3 → Frontend
- Define Git branching strategy and milestones
- Prepare repository skeleton and initial README

Output: Team assignment sheet and GitHub repo initialized.

---

## Detailed: Knowledge Graph Schema (Expanded)
This subsection reiterates and expands the schema guidance from earlier steps. Key points:
- Keep node types minimal initially (Concept, Resource optional)
- Use 4–6 relationship types (PREREQUISITE, RELATED_TO, PART_OF, HAS_RESOURCE)
- Define node properties (id, name, description, domain)
- Draw the schema before importing into Neo4j

## Detailed: Text Preprocessing & Graph Construction (Expanded)
Step-by-step conversion examples are provided in the source file. The extraction workflow example ("Functions require variables") is included to show subject-verb-object mapping and mapping verbs to schema relations.

Stages covered in detail:
- Text cleaning (HTML, symbols, references)
- Sentence segmentation
- Tokenization
- POS tagging
- Named entity / concept extraction (spaCy, EntityRuler, custom dictionaries)
- Relation extraction (dependency parsing → mapping to schema relation)
- Graph construction and insertion into Neo4j

## Design recommendation (from source file)
Use a hybrid approach rather than fully automatic relation extraction in Phase 2: spaCy for segmentation and parsing, rule-based relation extraction using dependency patterns and a small verb→relation mapping, and ontology validation prior to insertion. This yields cleaner graphs for algorithmic use and is more reliable for a project timeline.

---

## Phase 1 Deliverables (consolidated)
- Problem Statement (1–2 pages)
- Literature Survey
- System Architecture Diagram
- Knowledge Graph Schema and Diagram
- Graph Construction Pipeline (step-wise with tooling)
- Search Pipeline and Decision Matrix
- Graph Algorithm Mapping Document
- Technology Stack Table
- Team Work Distribution and GitHub Repo Setup

**Result:** At the end of Phase 1 the team has a complete, validated blueprint; Phase 2 can start immediately without architectural indecision.

**Note:** The source emphasizes that these design steps are the most critical: getting them right makes implementation straightforward.
