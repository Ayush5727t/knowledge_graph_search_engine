# Phase 1 Weekly Plan (Week 1)

## Context
This document summarizes what we will complete this week for **Phase 1 (Research and System Design)**.  
we will also submit and explain `project_plan.md` as the main overall roadmap.

## Weekly Goal
Finish a complete design blueprint so implementation can start in Phase 2 without confusion.

## What we Will Do This Week
1. Finalize the **problem statement** (scope, objectives, and why semantic graph search is needed).
2. Prepare the **system architecture flow** from raw text to React UI via FastAPI and Neo4j.
3. Define the **knowledge graph schema**:
   - Node types
   - Relationship types (`PREREQUISITE`, `RELATED_TO`, `PART_OF`, `HAS_RESOURCE` / `MENTIONS`)
   - Core node/edge properties
4. finalise the structure of the **graph construction pipeline** (cleaning, NLP extraction, relation mapping, Neo4j insertion).
5. finalise the structure of the **search pipeline** (query preprocessing, node matching, traversal, ranking).
6. Map graph algorithms to use-cases:
   - BFS -> nearby concepts
   - DFS -> concept exploration
   - Topological Sort -> prerequisite order
   - Shortest Path -> best concept route
7. Finalize **technology stack choices** and rationale (React, FastAPI, Neo4j, spaCy, Python, JWT).
8. Confirm **team work division** and phase responsibilities.

## Planned Outputs by End of Week
- Problem statement write-up
- Architecture diagram
- Schema document + schema diagram
- Graph construction pipeline document
- Search pipeline + decision notes
- Algorithm mapping document
- Technology stack table
- Team responsibility sheet

## Execution Note
Phase 1 is **design-only**. No full feature implementation is planned this week; the focus is to lock architecture and schema quality first.

## Teacher Discussion Points
- How Phase 1 decisions reduce risk in later implementation phases
- Why hybrid extraction (spaCy + rule-based relation mapping) is chosen initially
- How each graph algorithm supports a specific search behavior
- Readiness criteria to move from Phase 1 to Phase 2
