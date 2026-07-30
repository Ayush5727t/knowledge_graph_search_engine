Phase 1 is purely **design**, not coding. By the end of it, everyone should know exactly what will be built in Phase 2.

---

# Step 1: Problem Statement

### Goal

Define exactly what the project solves.

### Implement

Write 1–2 pages covering:

* Existing search engine limitations
* Why knowledge graphs
* Why graph algorithms
* Objectives
* Scope
* Future scope (User-aware graph)

**Output**

* Problem Statement document

---

# Step 2: System Architecture

### Goal

Design the complete system flow.

### Implement

Create an architecture diagram like:

```text
          Raw Text
              │
      Text Preprocessing
              │
      Entity Extraction
              │
     Relation Extraction
              │
      Graph Construction
              │
           Neo4j
              │
      Graph Search Engine
              │
      Graph Algorithms
(BFS/DFS/Topological Sort)
              │
        FastAPI Backend
              │
          React UI
```

Decide:

* Components
* Inputs/Outputs
* Communication between modules

**Output**

* Architecture diagram

---

# Step 3: Knowledge Graph Schema

### Goal

Design your graph before building it.

### Implement

Define node types.

Example

```text
Topic
Concept
Entity
Resource
```

Define relationships.

```text
PREREQUISITE
RELATED_TO
PART_OF
MENTIONS
```

Example graph

```text
Python
 │
 ├── HAS_TOPIC
 │
Variables
 │
 ├── PREREQUISITE
 │
Functions
```

**Output**

* Graph schema document

---

# Step 4: Graph Construction Pipeline

### Goal

Decide how raw text becomes a graph.

### Implement

Pipeline:

```text
Raw Text
     │
Cleaning
     │
Sentence Splitting
     │
Tokenization
     │
NER
     │
Relation Extraction
     │
Create Nodes
     │
Create Edges
     │
Neo4j
```

For every stage decide:

* Input
* Output
* Library

Example

| Step                | Tool                 |
| ------------------- | -------------------- |
| Cleaning            | Python               |
| Tokenization        | spaCy                |
| NER                 | spaCy                |
| Relation Extraction | spaCy / Transformers |
| Graph Storage       | Neo4j                |

**Output**

* Graph construction pipeline

---

# Step 5: Search Pipeline

### Goal

Design how a search query is processed.

### Implement

```text
User Query
      │
Preprocess
      │
Find Matching Node
      │
Traverse Graph
      │
Run BFS / DFS
      │
Rank Results
      │
Display
```

Decide:

* Exact match?
* Synonyms?
* Multi-hop traversal?
* Ranking strategy?

**Output**

* Search pipeline diagram

---

# Step 6: Graph Algorithm Design

### Goal

Decide where each algorithm is used.

| Algorithm        | Purpose                    |
| ---------------- | -------------------------- |
| BFS              | Find nearby concepts       |
| DFS              | Explore related concepts   |
| Topological Sort | Learning order             |
| Shortest Path    | Best path between concepts |

Example

```text
Variables
    │
Functions
    │
Classes
    │
Inheritance
```

Searching **Classes**

BFS

```
Classes
↑
Functions
↑
Variables
```

Topological Sort

```
Variables
↓
Functions
↓
Classes
↓
Inheritance
```

**Output**

* Algorithm mapping document

---

# Step 7: Technology Stack

Finalize tools.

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

---

# Step 8: Team Work Division

Assign ownership.

| Member   | Responsibility |
| -------- | -------------- |
| Member 1 | Graph          |
| Member 2 | Backend + NLP  |
| Member 3 | Frontend       |

Define Git branches and milestones.

---

# Deliverables at the End of Phase 1

* ✅ Problem Statement
* ✅ Literature Survey
* ✅ System Architecture Diagram
* ✅ Knowledge Graph Schema
* ✅ Graph Construction Pipeline
* ✅ Search Pipeline
* ✅ Graph Algorithm Mapping
* ✅ Technology Stack
* ✅ Team Work Distribution
* ✅ GitHub Repository Setup

**Result:** At the end of Phase 1, you won't have written the application yet, but you'll have a complete blueprint. Phase 2 can then begin with graph construction immediately, without making architectural decisions during implementation.










These are the **hardest and most important** parts of your project. If you get these right, the rest is mostly implementation.

---

# 1. Creating the Knowledge Graph Schema

This is **not coding**. It's deciding **what objects exist in your graph and how they're connected.**

## Step 1: Decide the node types

Ask:

> What "things" exist in my domain?

Example (Computer Science):

```text
Programming
Python
Variables
Functions
Loops
Classes
```

Each of these becomes a **Concept** node.

You don't need many node types initially.

```text
Concept
Resource (optional)
```

---

## Step 2: Decide relationships

Now ask:

> How can two concepts be related?

Example:

```text
Variables ----PREREQUISITE----> Functions

Functions ----PREREQUISITE----> Classes

Python ----HAS_TOPIC----> Variables

Variables ----RELATED_TO----> Data Types
```

Your project will probably only need **4–6 relationship types**.

Example:

```
PREREQUISITE
RELATED_TO
PART_OF
HAS_RESOURCE
```

---

## Step 3: Define node properties

Every node stores information.

Example

```json
{
"id":23,
"name":"Functions",
"description":"Reusable blocks of code",
"domain":"Python"
}
```

---

## Step 4: Draw the schema

Before Neo4j, literally draw it.

```text
Programming
      │
 HAS_TOPIC
      │
Python
      │
 HAS_TOPIC
      │
Variables
      │
PREREQUISITE
      │
Functions
      │
PREREQUISITE
      │
Classes
```

Once the schema is fixed, Phase 2 becomes much easier.

---

# 2. Text Preprocessing & Graph Construction

This is how **raw text becomes a graph**.

Suppose your input is:

> "Python functions are reusable blocks of code. Functions require variables."

---

## Step 1: Text Cleaning

Remove unnecessary content.

* HTML
* Extra spaces
* Special symbols
* References

Input

```
Python functions are reusable blocks of code.
```

Output

```
Python functions are reusable blocks of code
```

---

## Step 2: Sentence Splitting

Split into sentences.

```
Sentence 1

Python functions are reusable blocks of code.

Sentence 2

Functions require variables.
```

spaCy does this automatically.

---

## Step 3: Tokenization

Split each sentence into words.

```
Python

functions

are

reusable

blocks

of

code
```

---

## Step 4: POS Tagging

Determine the role of every word.

Example

```
Python → Proper Noun

functions → Noun

require → Verb

variables → Noun
```

This helps identify relationships.

---

## Step 5: Named Entity / Concept Extraction

This is where you identify **nodes**.

Sentence

```
Functions require variables.
```

Extract

```
Functions

Variables
```

These become graph nodes.

You can use:

* spaCy NER
* Rule-based matching (`EntityRuler`)
* Custom dictionaries (recommended for educational domains)

---

## Step 6: Relation Extraction

Now find the **edge**.

Sentence

```
Functions require variables.
```

Subject

```
Functions
```

Verb

```
require
```

Object

```
Variables
```

Map it to your schema:

```
Functions

↓

PREREQUISITE

↓

Variables
```

The relation in the text ("require") is converted into one of your predefined relationship types (`PREREQUISITE`).

---

## Step 7: Graph Construction

Now convert everything into nodes and edges.

Example

```
Node:
Functions

Node:
Variables

Edge:
Functions
      │
PREREQUISITE
      │
Variables
```

Store this in Neo4j.

---

# Complete Pipeline

```text
Raw Text
      │
Text Cleaning
      │
Sentence Segmentation
      │
Tokenization
      │
POS Tagging
      │
Concept Extraction
      │
Relation Extraction
      │
Node Creation
      │
Edge Creation
      │
Neo4j
```

---

## One design decision I'd recommend

Don't try to make the graph **fully automatic** in the first version. General-purpose relation extraction is still an active research problem and often produces noisy graphs.

Instead, use a **hybrid approach**:

* **spaCy** for tokenization, sentence splitting, and dependency parsing.
* **Rule-based relation extraction** using dependency patterns and a small mapping of verbs (e.g., `requires` → `PREREQUISITE`, `contains` → `PART_OF`, `uses` → `RELATED_TO`).
* **Your own ontology** (the schema you designed) to validate every extracted node and relationship before inserting it into Neo4j.

This approach is much more reliable for a final-year project, demonstrates solid NLP and graph concepts, and gives you a cleaner knowledge graph for BFS, DFS, and other graph algorithms.
