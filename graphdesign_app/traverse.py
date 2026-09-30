"""Traversal methods ported from GRAPH-DESIGN/phase3.ipynb.

Same Cypher as the notebook (no label filter, same visited logic).
Each function returns (nodes, edges) so the UI can show
text results plus the traversed sub-graph.

Graph schema (from minor_phase__2.ipynb batch cells):
  MERGE (:Entity {name: ...})
  MERGE (s)-[:RELATION {name: row.relation}]->(t)
So the relation text lives in r.name; edges helper shows it,
falling back to type(r).

Node names are canonical (see build.py): lowercase with leading
determiners stripped, so triples share nodes and form a web.
app.py normalizes search inputs with canon() before calling here.
"""
import re

from db import run as _run

_DET = ("the ", "a ", "an ")


def canon(text):
    """Same key as canonicalize() in the refined extraction notebook."""
    key = re.sub(r"\s+", " ", str(text or "").strip()).lower()
    for det in _DET:
        if key.startswith(det):
            return key[len(det):]
    return key


def _edges(driver, database, names):
    # Mirrors the notebook verify query: MATCH (a)-[r]->(b) RETURN a, r, b
    if not names:
        return []
    rows = _run(
        driver,
        database,
        "MATCH (a)-[r]->(b) WHERE a.name IN $names AND b.name IN $names "
        "RETURN a.name AS s, coalesce(r.name, type(r)) AS rel, b.name AS t LIMIT 200",
        {"names": list(names)},
    )
    return [(row["s"], row["rel"], row["t"]) for row in rows]


def _wrap(driver, database, start, nodes):
    nodes = [n for n in dict.fromkeys(nodes) if n and n != start]
    return nodes, _edges(driver, database, [start] + nodes)


def _path_edges(driver, database, path):
    # Only the edges along the path, not every edge between path nodes.
    if len(path) < 2:
        return []
    rows = _run(
        driver,
        database,
        "UNWIND $pairs AS p MATCH (a {name: p[0]})-[r]-(b {name: p[1]}) "
        "RETURN a.name AS s, coalesce(r.name, type(r)) AS rel, b.name AS t",
        {"pairs": [[path[i], path[i + 1]] for i in range(len(path) - 1)]},
    )
    return [(row["s"], row["rel"], row["t"]) for row in rows]


def exact(driver, database, entity):
    # phase3: exact_match returns [entity] if the node exists, else [].
    rows = _run(
        driver, database,
        "MATCH (n {name: $entity}) RETURN n.name AS entity LIMIT 1",
        {"entity": entity},
    )
    found = [r["entity"] for r in rows]
    return found, _edges(driver, database, found)


def one_hop(driver, database, entity, limit=50):
    rows = _run(
        driver, database,
        "MATCH (n {name: $entity})-[]-(m) RETURN DISTINCT m.name AS entity LIMIT $limit",
        {"entity": entity, "limit": limit},
    )
    return _wrap(driver, database, entity, [r["entity"] for r in rows])


def two_hop(driver, database, entity, limit=100):
    rows = _run(
        driver, database,
        "MATCH (n {name: $entity})-[*1..2]-(m) RETURN DISTINCT m.name AS entity LIMIT $limit",
        {"entity": entity, "limit": limit},
    )
    return _wrap(driver, database, entity, [r["entity"] for r in rows])


def directed(driver, database, entity, limit=50):
    rows = _run(
        driver, database,
        "MATCH (n {name: $entity})-[]->(m) RETURN DISTINCT m.name AS entity LIMIT $limit",
        {"entity": entity, "limit": limit},
    )
    return _wrap(driver, database, entity, [r["entity"] for r in rows])


def reverse(driver, database, entity, limit=50):
    rows = _run(
        driver, database,
        "MATCH (n {name: $entity})<-[]-(m) RETURN DISTINCT m.name AS entity LIMIT $limit",
        {"entity": entity, "limit": limit},
    )
    return _wrap(driver, database, entity, [r["entity"] for r in rows])


def rel_filtered(driver, database, entity, relation, limit=50):
    # Notebook uses a dynamic type -[:REL]-, but the minor_phase__2 batch
    # build stores generic [:RELATION {name: ...}]. Match both.
    rel = relation.strip()
    if not rel:
        return [], []
    rows = _run(
        driver, database,
        "MATCH (n {name: $entity})-[r]-(m) "
        "WHERE toLower(coalesce(r.name, '')) = toLower($rel) OR toUpper(type(r)) = $upper "
        "RETURN DISTINCT m.name AS entity LIMIT $limit",
        {"entity": entity, "rel": rel, "upper": rel.upper().replace(" ", "_"), "limit": limit},
    )
    return _wrap(driver, database, entity, [r["entity"] for r in rows])


def bfs(driver, database, entity, depth=3, limit=100):
    # phase3: visited starts with entity; one query per level.
    visited = {entity}
    order = []
    level = [entity]
    for _ in range(depth):
        if not level:
            break
        rows = _run(
            driver, database,
            "MATCH (n)-[]-(m) WHERE n.name IN $entities RETURN DISTINCT m.name AS entity",
            {"entities": level},
        )
        nxt = []
        for r in rows:
            name = r["entity"]
            if name in visited:
                continue
            visited.add(name)
            order.append(name)
            nxt.append(name)
            if len(order) >= limit:
                return _wrap(driver, database, entity, order[:limit])
        level = nxt
    return _wrap(driver, database, entity, order[:limit])


def dfs(driver, database, entity, depth=3, limit=100):
    # phase3: iterative stack, visited marked on pop, reversed neighbors.
    visited = set()
    order = []
    stack = [(entity, 0)]
    while stack:
        current, d = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        if d >= depth:
            continue
        rows = _run(
            driver, database,
            "MATCH (n {name: $entity})-[]-(m) RETURN DISTINCT m.name AS entity",
            {"entity": current},
        )
        neighbors = [r["entity"] for r in rows]
        for neighbor in reversed(neighbors):
            if neighbor not in visited:
                order.append(neighbor)
                if len(order) >= limit:
                    return _wrap(driver, database, entity, order[:limit])
                stack.append((neighbor, d + 1))
    return _wrap(driver, database, entity, order[:limit])


def shortest(driver, database, source, target):
    # phase3: returns the full path including the source node.
    rows = _run(
        driver, database,
        "MATCH p = shortestPath((a {name: $source})-[*]-(b {name: $target})) "
        "RETURN [node IN nodes(p) | node.name] AS path LIMIT 1",
        {"source": source, "target": target},
    )
    if not rows or not rows[0]["path"]:
        return [], []
    path = list(rows[0]["path"])
    return path, _path_edges(driver, database, path)


def combined(driver, database, entity, minimum=5, limit=100):
    # phase3: exact -> one_hop -> two_hop until minimum_results, deduped.
    found, _ = exact(driver, database, entity)
    nodes = list(found)
    if len(nodes) < minimum:
        more, _ = one_hop(driver, database, entity, limit=limit)
        nodes += [n for n in more if n not in nodes]
    if len(nodes) < minimum:
        more, _ = two_hop(driver, database, entity, limit=limit)
        nodes += [n for n in more if n not in nodes]
    nodes = nodes[:limit]
    names = [entity] + [n for n in nodes if n != entity]
    return nodes, _edges(driver, database, names)
