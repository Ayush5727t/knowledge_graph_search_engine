"""Basic Streamlit viewer for AuraDB. No sidebar, top-to-bottom only."""
import time
import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

import config
import db
import traverse

st.title("Knowledge Graph Viewer")

# 1. Connection
st.header("1. Connection")
saved = config.get_settings()
uri = st.text_input("URI", saved["uri"])
user = st.text_input("Username", saved["user"])
password = st.text_input("Password", saved["password"], type="password")
database = st.text_input("Database", saved["database"])

if st.button("Connect"):
    try:
        driver = db.get_driver(uri, user, password)
        driver.verify_connectivity()
        n, e = db.counts(driver, database)
        st.session_state.driver = driver
        st.session_state.conn = {"uri": uri, "user": user, "database": database}
        st.success(f"Connected. Nodes: {n}, Edges: {e}")
    except Exception as err:
        st.error(f"Connect failed: {err}")

# 2. Search
st.header("2. Search")
entity = st.text_input("Entity", "Algiers")
target = st.text_input("Target (shortest path only)", "Mediterranean coast")
relation = st.text_input("Relation (relationship-filtered only)", "located_on")
algo = st.selectbox(
    "Algorithm",
    ["Exact-Match", "1-Hop", "2-Hop", "BFS", "DFS", "Directed", "Reverse", "Shortest-Path", "Relationship-Filtered", "Combined"],
)
depth = st.slider("Depth (BFS/DFS)", 1, 3, 2)
limit = st.slider("Limit", 10, 100, 50)

if st.button("Run"):
    entity = traverse.canon(entity.strip())
    target = traverse.canon(target.strip())
    relation = relation.strip()
    if "driver" not in st.session_state:
        st.error("Click Connect first.")
    elif not entity:
        st.error("Type an entity name.")
    else:
        driver = st.session_state.driver
        start = time.perf_counter()
        try:
            if algo == "Exact-Match":
                nodes, edges = traverse.exact(driver, database, entity)
            elif algo == "1-Hop":
                nodes, edges = traverse.one_hop(driver, database, entity, limit)
            elif algo == "2-Hop":
                nodes, edges = traverse.two_hop(driver, database, entity, limit)
            elif algo == "BFS":
                nodes, edges = traverse.bfs(driver, database, entity, depth, limit)
            elif algo == "DFS":
                nodes, edges = traverse.dfs(driver, database, entity, depth, limit)
            elif algo == "Directed":
                nodes, edges = traverse.directed(driver, database, entity, limit)
            elif algo == "Reverse":
                nodes, edges = traverse.reverse(driver, database, entity, limit)
            elif algo == "Shortest-Path":
                nodes, edges = traverse.shortest(driver, database, entity, target)
            elif algo == "Relationship-Filtered":
                nodes, edges = traverse.rel_filtered(driver, database, entity, relation, limit)
            else:
                nodes, edges = traverse.combined(driver, database, entity, limit)
            st.session_state.result = (algo, entity, nodes, edges, time.perf_counter() - start)
        except Exception as err:
            st.error(f"Query failed: {err}")

# 3. Showcases
if "result" in st.session_state:
    algo, entity, nodes, edges, secs = st.session_state.result

    st.header("3. Results (text)")
    st.write(f"{algo} from '{entity}': {len(nodes)} found in {secs:.3f}s")
    for i, name in enumerate(nodes, 1):
        st.write(f"{i}. {name}")

    st.header("4. Path showcase (text)")
    if algo == "Shortest-Path":
        # shortest returns the full path including the source (phase3.ipynb).
        st.code(" -> ".join(nodes) if nodes else "No path found")
        for i in range(len(nodes) - 1):
            a, b = nodes[i], nodes[i + 1]
            hit = next(((s, r, t) for s, r, t in edges if {s, t} == {a, b}), None)
            if hit and hit[0] == b:
                st.write(f"{i + 1}. {a} <--{hit[1]}-- {b}")
            else:
                st.write(f"{i + 1}. {a} --{hit[1] if hit else '?'}--> {b}")
    else:
        st.code(f"{entity} -> {len(nodes)} neighbor(s), {len(edges)} edge(s) shown below")

    st.header("5. Traversed nodes (graph + text)")
    if edges:
        graph = nx.DiGraph()
        for s, r, t in edges:
            graph.add_edge(s, t, label=r)
        fig, ax = plt.subplots(figsize=(8, 5))
        pos = nx.spring_layout(graph, seed=42)
        nx.draw(graph, pos, with_labels=True, node_size=1200, font_size=8, arrows=True, ax=ax)
        labels = nx.get_edge_attributes(graph, "label")
        nx.draw_networkx_edge_labels(graph, pos, edge_labels=labels, font_size=7, ax=ax)
        st.pyplot(fig)
        st.dataframe(pd.DataFrame(edges, columns=["source", "relation", "target"]))
    else:
        st.write("No edges to draw. Results above are the full answer.")
